"""Tests for the IO-4 Bricklet 2.0."""

# pylint: disable=duplicate-code  # The devices of a family have a similar API, and so have their tests

import asyncio
from collections.abc import AsyncGenerator
from contextlib import aclosing, asynccontextmanager, suppress
from decimal import Decimal
from typing import Any

import pytest

from tinkerforge_async.bricklet_io4_v2 import (
    BrickletIO4V2,
    GetCaptureInputCallbackConfiguration,
    GetConfiguration,
    GetEdgeCountConfiguration,
    GetMonoflop,
    GetPWMConfiguration,
)
from tinkerforge_async.devices import AdvancedCallbackConfiguration, Event, SimpleCallbackConfiguration
from tinkerforge_async.ip_connection import NotConnectedError

from .device_tests import DeviceTests
from .fake_connection import Call, FakeConnection, read_events, request, run, summary, take

DEVICE = BrickletIO4V2
FunctionID = BrickletIO4V2.FunctionID
CallbackID = BrickletIO4V2.CallbackID
Direction = BrickletIO4V2.Direction
EdgeType = BrickletIO4V2.EdgeType

CALLS = [
    Call("set_value", FunctionID.SET_VALUE, {"value": (True, False, 1, 0)}, sent=("4!", ((True, False, True, False),))),
    Call(
        "set_value",
        FunctionID.SET_VALUE,
        {"value": [False, False, False, True], "response_expected": False},
        sent=("4!", ((False, False, False, True),)),
        response_expected=False,
    ),
    Call(
        "get_value",
        FunctionID.GET_VALUE,
        reply=("4!", ((True, False, False, True),)),
        result=(True, False, False, True),
    ),
    Call("set_selected_value", FunctionID.SET_SELECTED_VALUE, {"channel": 3, "value": True}, sent=("B !", (3, True))),
    Call("set_selected_value", FunctionID.SET_SELECTED_VALUE, {"channel": 0, "value": 0}, sent=("B !", (0, False))),
    # The default is an input with pull-up
    Call("set_configuration", FunctionID.SET_CONFIGURATION, {"channel": 0}, sent=("B c !", (0, b"i", True))),
    Call(
        "set_configuration",
        FunctionID.SET_CONFIGURATION,
        {"channel": 3, "direction": Direction.OUT, "value": False},
        sent=("B c !", (3, b"o", False)),
    ),
    Call(
        "set_configuration",
        FunctionID.SET_CONFIGURATION,
        {"channel": 1, "direction": "o"},
        sent=("B c !", (1, b"o", True)),
    ),
    Call(
        "get_configuration",
        FunctionID.GET_CONFIGURATION,
        {"channel": 2},
        sent=("B", (2,)),
        reply=("c !", ("o", True)),
        result=GetConfiguration(Direction.OUT, True),
    ),
    Call(
        "set_input_value_callback_configuration",
        FunctionID.SET_INPUT_VALUE_CALLBACK_CONFIGURATION,
        {"channel": 0},
        sent=("B I !", (0, 0, False)),
    ),
    Call(
        "set_input_value_callback_configuration",
        FunctionID.SET_INPUT_VALUE_CALLBACK_CONFIGURATION,
        {"channel": 3, "period": Decimal("0.5"), "value_has_to_change": True},
        sent=("B I !", (3, 500, True)),
    ),
    Call(
        "set_callback_configuration",
        FunctionID.SET_INPUT_VALUE_CALLBACK_CONFIGURATION,
        {"sid": 2, "period": 1, "value_has_to_change": True},
        sent=("B I !", (2, 1000, True)),
    ),
    Call(
        "get_input_value_callback_configuration",
        FunctionID.GET_INPUT_VALUE_CALLBACK_CONFIGURATION,
        {"channel": 3},
        sent=("B", (3,)),
        reply=("I !", (500, True)),
        result=SimpleCallbackConfiguration(Decimal("0.5"), True),
    ),
    Call(
        "get_callback_configuration",
        FunctionID.GET_INPUT_VALUE_CALLBACK_CONFIGURATION,
        {"sid": 2},
        sent=("B", (2,)),
        reply=("I !", (500, True)),
        result=AdvancedCallbackConfiguration(Decimal("0.5"), True, None, None, None),
    ),
    Call(
        "set_all_input_value_callback_configuration",
        FunctionID.SET_ALL_INPUT_VALUE_CALLBACK_CONFIGURATION,
        sent=("I !", (0, False)),
    ),
    Call(
        "set_all_input_value_callback_configuration",
        FunctionID.SET_ALL_INPUT_VALUE_CALLBACK_CONFIGURATION,
        {"period": Decimal("0.5"), "value_has_to_change": True},
        sent=("I !", (500, True)),
    ),
    # The sid 4 are all inputs
    Call(
        "set_callback_configuration",
        FunctionID.SET_ALL_INPUT_VALUE_CALLBACK_CONFIGURATION,
        {"sid": 4, "period": 1, "value_has_to_change": True},
        sent=("I !", (1000, True)),
    ),
    Call(
        "get_all_input_value_callback_configuration",
        FunctionID.GET_ALL_INPUT_VALUE_CALLBACK_CONFIGURATION,
        reply=("I !", (500, True)),
        result=SimpleCallbackConfiguration(Decimal("0.5"), True),
    ),
    Call(
        "get_callback_configuration",
        FunctionID.GET_ALL_INPUT_VALUE_CALLBACK_CONFIGURATION,
        {"sid": 4},
        reply=("I !", (500, True)),
        result=AdvancedCallbackConfiguration(Decimal("0.5"), True, None, None, None),
    ),
    Call(
        "set_monoflop",
        FunctionID.SET_MONOFLOP,
        {"channel": 0, "value": True, "time": Decimal("1.5")},
        sent=("B ! I", (0, True, 1500)),
    ),
    Call(
        "set_monoflop",
        FunctionID.SET_MONOFLOP,
        {"channel": 3, "value": False, "time": 0},
        sent=("B ! I", (3, False, 0)),
    ),
    Call(
        "get_monoflop",
        FunctionID.GET_MONOFLOP,
        {"channel": 3},
        sent=("B", (3,)),
        reply=("! I I", (True, 1500, 500)),
        result=GetMonoflop(True, Decimal("1.5"), Decimal("0.5")),
    ),
    Call(
        "get_edge_count",
        FunctionID.GET_EDGE_COUNT,
        {"channel": 0},
        sent=("B !", (0, False)),
        reply=("I", (42,)),
        result=42,
    ),
    Call(
        "get_edge_count",
        FunctionID.GET_EDGE_COUNT,
        {"channel": 3, "reset_counter": True},
        sent=("B !", (3, True)),
        reply=("I", (0,)),
        result=0,
    ),
    Call(
        "set_edge_count_configuration",
        FunctionID.SET_EDGE_COUNT_CONFIGURATION,
        {"channel": 0},
        sent=("B B B", (0, 0, 100)),
    ),
    Call(
        "set_edge_count_configuration",
        FunctionID.SET_EDGE_COUNT_CONFIGURATION,
        {"channel": 3, "edge_type": EdgeType.BOTH, "debounce": Decimal("0.255")},
        sent=("B B B", (3, 2, 255)),
    ),
    Call(
        "set_edge_count_configuration",
        FunctionID.SET_EDGE_COUNT_CONFIGURATION,
        {"channel": 1, "edge_type": 1, "debounce": 0},
        sent=("B B B", (1, 1, 0)),
    ),
    Call(
        "get_edge_count_configuration",
        FunctionID.GET_EDGE_COUNT_CONFIGURATION,
        {"channel": 1},
        sent=("B", (1,)),
        reply=("B B", (1, 100)),
        result=GetEdgeCountConfiguration(EdgeType.FALLING, Decimal("0.1")),
    ),
    # The frequency is transferred in 1/10 Hz, the duty cycle in 1/100 %
    Call("set_pwm_configuration", FunctionID.SET_PWM_CONFIGURATION, {"channel": 0}, sent=("B I H", (0, 0, 0))),
    Call(
        "set_pwm_configuration",
        FunctionID.SET_PWM_CONFIGURATION,
        {"channel": 3, "frequency": Decimal("1000.5"), "duty_cycle": 0.5},
        sent=("B I H", (3, 10005, 5000)),
    ),
    Call(
        "get_pwm_configuration",
        FunctionID.GET_PWM_CONFIGURATION,
        {"channel": 3},
        sent=("B", (3,)),
        reply=("I H", (10005, 10000)),
        result=GetPWMConfiguration(Decimal("1000.5"), Decimal(1)),
    ),
]

CALLS += [
    Call(
        "set_capture_input_callback_configuration",
        FunctionID.SET_CAPTURE_INPUT_CALLBACK_CONFIGURATION,
        {"enable": True},
        sent=("! H", (True, 50)),
    ),
    Call(
        "set_capture_input_callback_configuration",
        FunctionID.SET_CAPTURE_INPUT_CALLBACK_CONFIGURATION,
        {"enable": False, "time_between_capture": 0.00002, "response_expected": False},
        sent=("! H", (False, 20)),
        response_expected=False,
    ),
    Call(
        "get_capture_input_callback_configuration",
        FunctionID.GET_CAPTURE_INPUT_CALLBACK_CONFIGURATION,
        reply=("! H", (True, 50)),
        result=GetCaptureInputCallbackConfiguration(True, Decimal("0.00005")),
    ),
]

REJECTED = [
    ("set_selected_value", {"channel": 4, "value": True}),
    ("set_configuration", {"channel": 4}),
    ("set_configuration", {"channel": 0, "direction": "x"}),
    ("get_configuration", {"channel": 4}),
    ("set_input_value_callback_configuration", {"channel": 4}),
    ("get_input_value_callback_configuration", {"channel": 4}),
    ("set_edge_count_callback_configuration", {"channel": 4}),
    ("set_edge_count_callback_configuration", {"channel": 0, "period": -1}),
    ("set_monoflop", {"channel": 4, "value": True, "time": 1}),
    ("get_monoflop", {"channel": 4}),
    ("get_edge_count", {"channel": 4}),
    ("set_edge_count_configuration", {"channel": 4}),
    ("set_edge_count_configuration", {"channel": 0, "edge_type": 3}),
    ("get_edge_count_configuration", {"channel": 4}),
    ("set_pwm_configuration", {"channel": 4}),
    ("get_pwm_configuration", {"channel": 4}),
    ("get_edge_count_callback_configuration", {"channel": 4}),
    # The time between two captures is 20 µs to 65535 µs
    ("set_capture_input_callback_configuration", {"enable": True, "time_between_capture": Decimal("0.000019")}),
    ("set_capture_input_callback_configuration", {"enable": True, "time_between_capture": Decimal("0.065536")}),
    # The sids are the channels 0 to 3, 4 for all channels, and 5 to 8 for the edge counters of the channels. The
    # captured inputs (sid 9) are not configured by a period.
    ("set_callback_configuration", {"sid": 9}),
    ("get_callback_configuration", {"sid": 9}),
]


def test_identity(bricklet: BrickletIO4V2) -> None:
    """The Bricklet knows who it is."""
    assert bricklet.DEVICE_IDENTIFIER.value == 2111
    assert bricklet.get_api_version() == (2, 0, 0)
    assert str(bricklet).startswith("IO-4 Bricklet 2.0 with uid 12345")


class TestRequests(DeviceTests):
    """The requests of the table `CALLS` and the invalid arguments of the table `REJECTED`."""


def callbacks(connection: FakeConnection) -> None:
    """Register one callback of each kind, and one unknown callback, that must be dropped."""
    connection.callback(CallbackID.INPUT_VALUE, "B ! !", 1, True, False)
    connection.callback(99)
    connection.callback(CallbackID.MONOFLOP_DONE, "B !", 3, True)
    connection.callback(CallbackID.ALL_INPUT_VALUE, "4! 4!", (False, True, False, False), (True, False, True, False))


def test_events_filtered_by_callback(bricklet: BrickletIO4V2, connection: FakeConnection) -> None:
    """The channel is the sid. The callback of all inputs is sid 4, its payload are the values of all channels."""
    callbacks(connection)
    assert summary(read_events(bricklet, events=(CallbackID.INPUT_VALUE,))) == [(1, CallbackID.INPUT_VALUE, False)]
    assert summary(read_events(bricklet, events=(CallbackID.MONOFLOP_DONE.value,))) == [
        (3, CallbackID.MONOFLOP_DONE, True)
    ]
    events = read_events(bricklet, events=(CallbackID.ALL_INPUT_VALUE,))
    assert summary(events) == [(4, CallbackID.ALL_INPUT_VALUE, (True, False, True, False))]
    assert events[0].additional == (False, True, False, False)  # The channels that changed


def test_events_filtered_by_sid(bricklet: BrickletIO4V2, connection: FakeConnection) -> None:
    """The callback of all inputs is split into the channels, unless the sid 4 is requested."""
    callbacks(connection)
    events = read_events(bricklet, sids=(1,))
    assert summary(events) == [(1, CallbackID.INPUT_VALUE, False), (1, CallbackID.ALL_INPUT_VALUE, False)]
    assert [event.additional for event in events] == [True, True]  # The value has changed

    assert summary(read_events(bricklet, sids=(0, 3))) == [
        (3, CallbackID.MONOFLOP_DONE, True),
        (0, CallbackID.ALL_INPUT_VALUE, True),
        (3, CallbackID.ALL_INPUT_VALUE, False),
    ]
    assert summary(read_events(bricklet, sids=(4,))) == [(4, CallbackID.ALL_INPUT_VALUE, (True, False, True, False))]


def test_captured_inputs_are_events_of_sid_9(bricklet: BrickletIO4V2, connection: FakeConnection) -> None:
    """The captured inputs are a stream of bitmasks. They are not split into the channels."""
    callbacks(connection)
    connection.callback(CallbackID.CAPTURE_INPUT, "64B", list(range(64)))
    connection.callback(CallbackID.EDGE_COUNT)  # Emulated by the library, so a packet with this id is dropped
    expected = [(9, CallbackID.CAPTURE_INPUT, bytes(range(64)))]
    assert summary(read_events(bricklet, sids=(9,))) == expected
    assert summary(read_events(bricklet, events=(CallbackID.CAPTURE_INPUT,))) == expected
    assert (9, CallbackID.CAPTURE_INPUT, bytes(range(64))) not in summary(read_events(bricklet, sids=(0, 4)))
    # The callback of all inputs is still split into the channels, if both are read
    assert summary(read_events(bricklet, sids=(2, 9))) == [(2, CallbackID.ALL_INPUT_VALUE, True)] + expected


def test_invalid_event_filters_are_rejected(bricklet: BrickletIO4V2) -> None:
    """The events are either filtered by callback or by sid. Unknown callbacks are rejected."""
    with pytest.raises(ValueError):
        read_events(bricklet, events=(CallbackID.INPUT_VALUE,), sids=(0,))
    with pytest.raises(ValueError):
        read_events(bricklet, events=(99,))


def test_all_events_are_read_without_a_filter(bricklet: BrickletIO4V2, connection: FakeConnection) -> None:
    """Without a filter the callbacks and the edge counters are read."""
    callbacks(connection)
    connection.reply(FunctionID.GET_EDGE_COUNT, "I", 7)

    async def scenario() -> list[Event]:
        await bricklet.set_edge_count_callback_configuration(channel=2, period=Decimal("0.001"))
        return await take(bricklet.read_events(), 4)

    assert sorted(summary(run(scenario())), key=lambda event: event[1].value) == [
        (1, CallbackID.INPUT_VALUE, False),
        (4, CallbackID.ALL_INPUT_VALUE, (True, False, True, False)),
        (3, CallbackID.MONOFLOP_DONE, True),
        (7, CallbackID.EDGE_COUNT, 7),
    ]


async def requests_sent(connection: FakeConnection, count: int) -> None:
    """Wait until the library has sent a number of requests."""
    async with asyncio.timeout(5):
        while len(connection.requests) < count:
            await asyncio.sleep(0.001)


async def read_until(bricklet: BrickletIO4V2, payload: int, **filters: Any) -> list[Event]:
    """
    Read the events of the edge counters until an event with the given payload is read. The number of events depends
    on the timing, because a reading replaces the previous reading, if it has not been read yet.
    """
    events = []
    async with asyncio.timeout(5):
        async with aclosing(bricklet.read_events(**filters)) as stream:
            async for event in stream:
                events.append(event)
                if event.payload == payload:
                    break
    return events


@asynccontextmanager
async def reading(bricklet: BrickletIO4V2, **filters: Any) -> AsyncGenerator[list[Event], None]:
    """Read the events in the background, while the context is active. The list is filled as they arrive."""
    events: list[Event] = []

    async def read() -> None:
        async with aclosing(bricklet.read_events(**filters)) as stream:
            async for event in stream:  # pragma: no branch  # The reader is cancelled, the stream never ends
                events.append(event)

    task = asyncio.create_task(read())
    try:
        yield events
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task


async def events_read(events: list[Event], count: int) -> None:
    """Wait until a number of events was read."""
    async with asyncio.timeout(5):
        while len(events) < count:
            await asyncio.sleep(0.001)


def test_edge_count_events_are_polled(bricklet: BrickletIO4V2, connection: FakeConnection) -> None:
    """
    The Bricklet has no callback for the edge counters, so the library polls them. The sid is the channel + 5. The
    counter is reset with every reading, so the payload is the number of edges per period.
    """
    for count in (0, 3, 3, 5):  # The first reading only resets the counter
        connection.reply(FunctionID.GET_EDGE_COUNT, "I", count)

    async def scenario() -> list[Event]:
        await bricklet.set_callback_configuration(sid=6, period=Decimal("0.001"))
        return await read_until(bricklet, 5, sids=(6,))

    events = run(scenario())
    assert {(event.sid, event.function_id) for event in events} == {(6, CallbackID.EDGE_COUNT)}
    assert [event.payload for event in events] in ([3, 3, 5], [3, 5], [5])
    assert set(connection.requests) == {request(FunctionID.GET_EDGE_COUNT, "B !", 1, True)}
    assert run(bricklet.get_edge_count_callback_configuration(channel=1)) == SimpleCallbackConfiguration(
        Decimal("0.001"), False
    )
    assert run(bricklet.get_callback_configuration(sid=6)) == AdvancedCallbackConfiguration(
        Decimal("0.001"), False, None, None, None
    )


def test_edge_count_events_if_the_value_has_to_change(bricklet: BrickletIO4V2, connection: FakeConnection) -> None:
    """A reading, that is equal to the previous reading, is dropped."""
    for count in (0, 3, 3, 3, 5):
        connection.reply(FunctionID.GET_EDGE_COUNT, "I", count)

    async def scenario() -> list[Event]:
        await bricklet.set_edge_count_callback_configuration(
            channel=0, period=Decimal("0.001"), value_has_to_change=True
        )
        async with reading(bricklet, events=(CallbackID.EDGE_COUNT,)) as events:
            await events_read(events, 2)
            # The reading stays 5 from now on, so there are no more events, but it is still polled
            await requests_sent(connection, len(connection.requests) + 3)
        return events

    assert summary(run(scenario())) == [(5, CallbackID.EDGE_COUNT, 3), (5, CallbackID.EDGE_COUNT, 5)]
    assert run(bricklet.get_edge_count_callback_configuration(channel=0)) == SimpleCallbackConfiguration(
        Decimal("0.001"), True
    )


def test_the_edge_counter_is_only_polled_while_it_is_read(bricklet: BrickletIO4V2, connection: FakeConnection) -> None:
    """
    The counter is polled by the reader of its events, not by a task of its own. Nothing is requested before the
    events are read, and nothing is left behind, when the reader is closed.
    """
    connection.reply(FunctionID.GET_EDGE_COUNT, "I", 1)

    async def scenario() -> None:
        tasks = asyncio.all_tasks()
        await bricklet.set_edge_count_callback_configuration(channel=0, period=Decimal("0.001"))
        await asyncio.sleep(0.02)
        assert not connection.requests
        assert asyncio.all_tasks() == tasks
        await take(bricklet.read_events(sids=(5,)), 2)
        requests = len(connection.requests)
        await asyncio.sleep(0.02)
        assert len(connection.requests) == requests
        assert asyncio.all_tasks() == tasks

    run(scenario())


def test_edge_count_polling_is_stopped(bricklet: BrickletIO4V2, connection: FakeConnection) -> None:
    """A period of 0 stops the polling, while the events are read. A new period starts it again."""
    connection.reply(FunctionID.GET_EDGE_COUNT, "I", 1)

    async def scenario() -> SimpleCallbackConfiguration:
        await bricklet.set_edge_count_callback_configuration(
            channel=0, period=0
        )  # It is not running, there is nothing to stop
        async with reading(bricklet, sids=(5,)) as events:
            await asyncio.sleep(0.02)
            assert not connection.requests
            await bricklet.set_edge_count_callback_configuration(channel=0, period=Decimal("0.001"))
            await events_read(events, 1)
            await bricklet.set_edge_count_callback_configuration(channel=0, period=0)
            await asyncio.sleep(0.01)  # A request, that was on its way, is done
            requests, count = len(connection.requests), len(events)
            await asyncio.sleep(0.02)
            assert (len(connection.requests), len(events)) == (requests, count)
        return await bricklet.get_edge_count_callback_configuration(channel=0)

    assert run(scenario()) == SimpleCallbackConfiguration(Decimal(0), False)


def test_a_new_edge_count_configuration_is_applied_while_the_events_are_read(
    bricklet: BrickletIO4V2, connection: FakeConnection
) -> None:
    """The reader does not wait for the end of the old period. The counter is synchronised again."""
    connection.reply(FunctionID.GET_EDGE_COUNT, "I", 4)

    async def scenario() -> None:
        await bricklet.set_edge_count_callback_configuration(channel=0, period=3600)
        async with reading(bricklet, sids=(5,)) as events:
            await requests_sent(connection, 1)  # The first reading, the next one is due in an hour
            await bricklet.set_edge_count_callback_configuration(channel=0, period=Decimal("0.001"))
            await events_read(events, 1)
            assert events[0].payload == 4
            assert len(connection.requests) >= 3  # The reading of the old period, and two of the new one

    run(scenario())


def test_all_readers_of_an_edge_counter_get_the_same_events(
    bricklet: BrickletIO4V2, connection: FakeConnection
) -> None:
    """
    The counter is reset by every reading, so it is polled once for all readers. They do not take the edges away from
    each other. A reader, that is added later, gets the events from then on, without resetting the counter itself.
    """
    for count in range(1000):
        connection.reply(FunctionID.GET_EDGE_COUNT, "I", count)

    async def scenario() -> None:
        tasks = asyncio.all_tasks()
        await bricklet.set_edge_count_callback_configuration(channel=0, period=Decimal("0.001"))
        async with reading(bricklet, sids=(5,)) as first:
            await events_read(first, 3)
            async with reading(bricklet, sids=(5,)) as second:
                await events_read(second, 3)
                await asyncio.sleep(0)  # Both readers have read the latest event
                assert second == first[-len(second) :]
                assert second[0].payload > 1  # It joined, it did not start over
            # The first reader goes on, when the second one is closed
            count = len(first)
            await events_read(first, count + 2)
        # Every reading was requested once, and was passed on: 1, 2, 3, ...
        payloads = [event.payload for event in first]
        assert payloads == list(range(1, len(payloads) + 1))
        assert asyncio.all_tasks() == tasks  # The poller is stopped with the last reader

    run(scenario())


def test_a_slow_reader_gets_all_edge_counts(bricklet: BrickletIO4V2, connection: FakeConnection) -> None:
    """The readings, that were not read yet, are kept for the reader, like the callbacks of the other devices."""
    for count in range(1000):
        connection.reply(FunctionID.GET_EDGE_COUNT, "I", count)

    async def scenario() -> list[int]:
        await bricklet.set_edge_count_callback_configuration(channel=0, period=Decimal("0.001"))
        async with aclosing(bricklet.read_events(sids=(5,))) as stream:
            async with asyncio.timeout(5):
                payloads = [(await anext(stream)).payload]
                await requests_sent(connection, len(connection.requests) + 10)
                return payloads + [(await anext(stream)).payload for _ in range(9)]

    assert run(scenario()) == list(range(1, 11))


def test_an_error_of_the_edge_counter_is_raised_by_the_reader(
    bricklet: BrickletIO4V2, connection: FakeConnection
) -> None:
    """
    If the connection is lost, all readers of the events fail. The error is not lost in a task, where it would be
    reported as "Task exception was never retrieved", while the readers wait forever. A new reader polls again.
    """
    connection.fail(FunctionID.GET_EDGE_COUNT, NotConnectedError("Tinkerforge IP Connection not connected."))

    async def read() -> None:
        with pytest.raises(NotConnectedError):
            await take(bricklet.read_events(sids=(5,)), 1)

    async def scenario() -> None:
        tasks = asyncio.all_tasks()
        await bricklet.set_edge_count_callback_configuration(channel=0, period=Decimal("0.001"))
        await asyncio.gather(read(), read())
        assert len(connection.requests) == 1
        await read()
        assert len(connection.requests) == 2
        assert asyncio.all_tasks() == tasks

    run(scenario())


def test_edge_count_polling_ends_if_the_bricklet_rejects_the_request(
    bricklet: BrickletIO4V2, connection: FakeConnection
) -> None:
    """The polling ends silently, and can be configured again."""
    connection.fail(FunctionID.GET_EDGE_COUNT, ValueError("Invalid parameter."))

    async def scenario() -> None:
        await bricklet.set_edge_count_callback_configuration(channel=0, period=Decimal("0.001"))
        async with reading(bricklet, sids=(5,)) as events:
            await requests_sent(connection, 1)
            await asyncio.sleep(0.02)
            assert len(connection.requests) == 1  # It does not try again
            await bricklet.set_edge_count_callback_configuration(channel=0, period=Decimal("0.001"))
            await requests_sent(connection, 2)
            assert not events

    run(scenario())
