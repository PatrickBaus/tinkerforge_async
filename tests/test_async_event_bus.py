"""Tests for the event bus, that distributes the packets of the IP connection to the devices."""

import asyncio
import gc
import weakref
from typing import Any

import pytest

from tinkerforge_async.async_event_bus import EventBus

from .fake_connection import run, take


async def started(task: asyncio.Task[Any]) -> None:
    """Give a task the time to run up to its first await, i.e. to register with the event bus."""
    for _ in range(3):
        await asyncio.sleep(0)
    assert not task.done()


def test_events_are_delivered_in_order() -> None:
    """A listener gets all events, that are published after it has registered."""

    async def scenario() -> list[str]:
        bus = EventBus()
        listener = asyncio.create_task(take(bus.register("/events/1"), 3))
        await started(listener)
        for event in ("a", "b", "c"):
            bus.publish("/events/1", event)
        return await listener

    assert run(scenario()) == ["a", "b", "c"]


def test_all_listeners_of_an_event_get_it() -> None:
    """An event is delivered to every listener, but not to the listeners of other events."""

    async def scenario() -> list[list[str]]:
        bus = EventBus()
        first = asyncio.create_task(take(bus.register("/events/1"), 1))
        second = asyncio.create_task(take(bus.register("/events/1"), 1))
        other = asyncio.create_task(take(bus.register("/events/2"), 1))
        await asyncio.gather(started(first), started(second), started(other))
        bus.publish("/events/1", "one")
        bus.publish("/events/2", "two")
        results: list[list[str]] = await asyncio.gather(first, second, other)
        return results

    assert run(scenario()) == [["one"], ["one"], ["two"]]


def test_events_without_listener_are_dropped() -> None:
    """Events are not stored for listeners, that register later."""

    async def scenario() -> list[str]:
        bus = EventBus()
        bus.publish("/events/1", "lost")
        listener = asyncio.create_task(take(bus.register("/events/1"), 1))
        await started(listener)
        bus.publish("/events/1", "delivered")
        return await listener

    assert run(scenario()) == ["delivered"]


def test_a_listener_is_removed_when_it_stops_listening() -> None:
    """A listener that has left gets no more events, and the other listeners are not affected."""

    async def scenario() -> list[str]:
        bus = EventBus()
        leaving = asyncio.create_task(take(bus.register("/events/1"), 1))
        staying = asyncio.create_task(take(bus.register("/events/1"), 2))
        await asyncio.gather(started(leaving), started(staying))
        bus.publish("/events/1", "first")
        assert await leaving == ["first"]
        bus.publish("/events/1", "second")
        assert await staying == ["first", "second"]

        # Nobody is listening any more, the bus has cleaned up and can be used again
        bus.publish("/events/1", "lost")
        listener = asyncio.create_task(take(bus.register("/events/1"), 1))
        await started(listener)
        bus.publish("/events/1", "third")
        return await listener

    assert run(scenario()) == ["third"]


def test_a_cancelled_listener_is_removed() -> None:
    """Cancelling the task of a listener unregisters it."""

    async def scenario() -> bool:
        bus = EventBus()
        listener = asyncio.create_task(take(bus.register("/events/1"), 1))
        await started(listener)
        listener.cancel()
        await asyncio.gather(listener, return_exceptions=True)
        bus.publish("/events/1", "lost")  # Must not raise
        return listener.cancelled()

    assert run(scenario())


def test_a_listener_is_registered_when_register_is_called() -> None:
    """
    A listener must not miss the events, that are published before it is iterated for the first time. It can register,
    then trigger the events, and read them afterwards.
    """

    async def scenario() -> list[str]:
        bus = EventBus()
        listener = bus.register("/events/1")
        bus.publish("/events/1", "early")
        await asyncio.sleep(0)
        bus.publish("/events/1", "later")
        return await take(listener, 2)

    assert run(scenario()) == ["early", "later"]


class Event:  # pylint: disable=too-few-public-methods
    """An event, that can be referenced weakly."""


def test_a_listener_that_is_never_iterated_is_removed() -> None:
    """A listener, that was registered and then dropped without ever being iterated, must not collect events."""

    async def scenario() -> bool:
        bus = EventBus()
        bus.register("/events/1")  # The listener is dropped at once
        gc.collect()
        event = Event()
        reference = weakref.ref(event)
        bus.publish("/events/1", event)
        del event
        gc.collect()
        return reference() is None

    assert run(scenario())


def test_all_listeners_can_be_told_to_raise() -> None:
    """An error is raised by all listeners of all events, after the events published before it. They are removed."""

    async def scenario() -> list[str]:
        bus = EventBus()
        first, second = bus.register("/events/1"), bus.register("/events/2")
        bus.publish("/events/1", "delivered")
        bus.fail(ConnectionError("lost"))
        assert await anext(first) == "delivered"
        for listener in (first, second):
            with pytest.raises(ConnectionError, match="lost"):
                await anext(listener)

        # The listeners that failed are gone, and the bus can be used again
        bus.publish("/events/1", "lost")
        listener = bus.register("/events/1")
        bus.publish("/events/1", "again")
        return await take(listener, 1)

    assert run(scenario()) == ["again"]
