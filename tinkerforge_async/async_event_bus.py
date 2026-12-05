"""
A lightweight event bus for the asyncio framework, that relies on asynchronous
generators to deliver messages.
"""

import asyncio
from collections.abc import AsyncGenerator
from typing import Any
from weakref import WeakSet


class _Failure:  # pylint: disable=too-few-public-methods
    """An error in the queue of a listener, that is raised by the listener instead of yielding an event."""

    def __init__(self, error: BaseException) -> None:
        self.error = error


class EventBus:
    """
    An event bus that is using the async generator syntax for distributing events.
    It uses dicts and sets internally to ensure good performance.
    """

    def __init__(self) -> None:
        # The queues are referenced weakly. A queue is owned by the generator of its listener and vanishes with it.
        self.__listeners: dict[str, WeakSet[asyncio.Queue[Any]]] = {}

    def register(self, event_name: str) -> AsyncGenerator[Any, None]:
        """
        Listen for the events called `event_name`. The listener is registered when this function is called, not when
        the generator is iterated for the first time. All events published from then on are queued for the listener, so
        that it can register, then trigger the events, e.g. by a request, and read them afterwards without missing one.

        The listener is removed when the generator is closed. A generator that is never iterated cannot be closed, it
        is removed when it is garbage collected.

        Parameters
        ----------
        event_name: str
            The type of event to listen for.

        Returns
        -------
        AsyncGenerator
            The generator that yields the events
        """
        queue: asyncio.Queue[Any] = asyncio.Queue()
        self.__listeners.setdefault(event_name, WeakSet()).add(queue)
        return self.__listen(event_name, queue)

    async def __listen(self, event_name: str, queue: asyncio.Queue[Any]) -> AsyncGenerator[Any, None]:
        """
        Yield the events of a listener and remove the listener, when the generator is closed.

        Parameters
        ----------
        event_name: str
            The type of event the listener is registered for.
        queue: asyncio.Queue
            The queue of the listener

        Yields
        -------
        Any
            The events

        Raises
        ------
        BaseException
            The error passed to `fail()`
        """
        try:
            while "listening":
                event = await queue.get()
                if isinstance(event, _Failure):
                    raise event.error
                yield event
        finally:
            self.__listeners[event_name].discard(queue)
            self.__prune(event_name)

    def __prune(self, event_name: str) -> None:
        """
        Remove an event, if nobody listens for it any more.

        Parameters
        ----------
        event_name: str
            The type of event
        """
        if not self.__listeners.get(event_name, True):
            del self.__listeners[event_name]

    def publish(self, event_name: str, event: Any) -> None:
        """
        Publish an event called `event_name` with the payload `event`.

        Parameters
        ----------
        event_name: str
            The event address.
        event: any
            The data to be published.
        """
        # Copy the queues, because a listener that is garbage collected, is removed from the set at any time
        for queue in tuple(self.__listeners.get(event_name, ())):
            queue.put_nowait(event)
        self.__prune(event_name)  # The listeners, that were never iterated, do not clean up after themselves

    def fail(self, error: BaseException) -> None:
        """
        Raise an error in all listeners of all events, e.g. because the source of the events is gone and the listeners
        would wait forever. The events published before are delivered first. The listeners end with the error.

        Parameters
        ----------
        error: BaseException
            The error to raise
        """
        for event_name in tuple(self.__listeners):
            self.publish(event_name, _Failure(error))
