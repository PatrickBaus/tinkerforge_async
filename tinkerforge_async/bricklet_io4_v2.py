"""
Module for the Tinkerforge IO-4 Bricklet 2.0 (https://www.tinkerforge.com/en/doc/Hardware/Bricklets/IO4_V2.html)
implemented using Python asyncio. It does the low-level communication with the Tinkerforge ip connection and also
handles conversion of raw units to SI units.
"""

# pylint: disable=duplicate-code  # Many sensors of different generations have a similar API
from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator, Sequence
from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum, unique
from typing import TYPE_CHECKING, NamedTuple, TypeAlias, cast, override

from .devices import (
    AdvancedCallbackConfiguration,
    BrickletWithMCU,
    DeviceIdentifier,
    Event,
    SimpleCallbackConfiguration,
)
from .devices import ThresholdOption as Threshold
from .devices import _FunctionID
from .helper import Duration, _Failure, join, ms_to_seconds, seconds_to_ms
from .ip_connection_helper import pack_payload, unpack_payload
from .quantities import Quantity

if TYPE_CHECKING:
    from .ip_connection import HeaderPayload, IPConnectionAsync


@unique
class CallbackID(Enum):
    """
    The callbacks available to this bricklet
    """

    INPUT_VALUE = 17
    ALL_INPUT_VALUE = 18
    MONOFLOP_DONE = 19
    EDGE_COUNT = 20  # Not a callback of the Bricklet. It is emulated by polling the edge counter.
    CAPTURE_INPUT = 22


@unique
class FunctionID(_FunctionID):
    """
    The function calls available to this bricklet
    """

    SET_VALUE = 1
    GET_VALUE = 2
    SET_SELECTED_VALUE = 3
    SET_CONFIGURATION = 4
    GET_CONFIGURATION = 5
    SET_INPUT_VALUE_CALLBACK_CONFIGURATION = 6
    GET_INPUT_VALUE_CALLBACK_CONFIGURATION = 7
    SET_ALL_INPUT_VALUE_CALLBACK_CONFIGURATION = 8
    GET_ALL_INPUT_VALUE_CALLBACK_CONFIGURATION = 9
    SET_MONOFLOP = 10
    GET_MONOFLOP = 11
    GET_EDGE_COUNT = 12
    SET_EDGE_COUNT_CONFIGURATION = 13
    GET_EDGE_COUNT_CONFIGURATION = 14
    SET_PWM_CONFIGURATION = 15
    GET_PWM_CONFIGURATION = 16
    SET_CAPTURE_INPUT_CALLBACK_CONFIGURATION = 20
    GET_CAPTURE_INPUT_CALLBACK_CONFIGURATION = 21


@unique
class Direction(Enum):
    """
    Configures a pin as input or output
    """

    IN = "i"
    OUT = "o"


@unique
class EdgeType(Enum):
    """
    Trigger at a rising or falling edge or both
    """

    RISING = 0
    FALLING = 1
    BOTH = 2


@dataclass
class _EdgeCounter:
    """
    The callback configuration of the edge counter of a channel and the readers of its events. The Bricklet has no
    callback for it, so it is polled while its events are read by `BrickletIO4V2.read_events()`.
    """

    period: Decimal = Decimal(0)
    value_has_to_change: bool = False
    # Set, when the configuration is changed. It is replaced by a new event then, so the poller, that waits for it,
    # has to get the event before it reads the configuration.
    changed: asyncio.Event = field(default_factory=asyncio.Event)
    # The queues of the readers. Each holds the readings, that its reader has not read yet, and the error, that ended
    # the polling. They are not limited, like the queues of the callbacks of the IP connection, so no reading is lost.
    readers: set[asyncio.Queue[Event | _Failure]] = field(default_factory=set)
    # The task, that polls the counter for all readers. It only exists, while there is a reader. A single task polls
    # the counter, because the counter is reset by every reading, so two would take the edges away from each other.
    poller: asyncio.Task[None] | None = None

    def publish(self, item: Event | _Failure) -> None:
        """Pass a reading, or the error that ended the polling, to all readers."""
        for queue in self.readers:
            queue.put_nowait(item)


class GetConfiguration(NamedTuple):
    direction: Direction
    value: bool


class GetInputValueCallbackConfiguration(NamedTuple):
    period: Decimal
    value_has_to_change: bool


class GetMonoflop(NamedTuple):
    value: bool
    time: Decimal
    time_remaining: Decimal


class GetEdgeCountConfiguration(NamedTuple):
    edge_type: EdgeType
    debounce: Decimal


class GetPWMConfiguration(NamedTuple):
    frequency: Decimal
    duty_cycle: Decimal


class GetCaptureInputCallbackConfiguration(NamedTuple):
    enable: bool
    time_between_capture: Decimal


FREQUENCY = Quantity(10)  # raw: 1/10 Hz
DUTY_CYCLE = Quantity(10_000)  # raw: 1/100 %, the SI value is the ratio, i.e. 1 is 100 %
TIME_BETWEEN_CAPTURE = Quantity(1_000_000)  # raw: µs


class BrickletIO4V2(BrickletWithMCU):  # pylint: disable=too-many-public-methods
    """
    4-channel digital input/output
    """

    DEVICE_IDENTIFIER = DeviceIdentifier.BRICKLET_IO_4_V2
    DEVICE_DISPLAY_NAME = "IO-4 Bricklet 2.0"

    # Convenience imports, so that the user does not need to additionally import them
    CallbackID: TypeAlias = CallbackID
    FunctionID = FunctionID
    Direction: TypeAlias = Direction
    EdgeType: TypeAlias = EdgeType

    CALLBACK_FORMATS = {
        CallbackID.INPUT_VALUE: "B ! !",
        CallbackID.ALL_INPUT_VALUE: "4! 4!",
        CallbackID.MONOFLOP_DONE: "B !",
        CallbackID.CAPTURE_INPUT: "64B",
    }

    # No CHANNELS table: sids 5..8 emulate EDGE_COUNT by polling (not in CALLBACK_FORMATS), sids 0..3
    # have no single-pin input getter, and callback configuration is handled directly by this class.
    SID_TO_CALLBACK = {
        0: (CallbackID.INPUT_VALUE, CallbackID.MONOFLOP_DONE),
        1: (CallbackID.INPUT_VALUE, CallbackID.MONOFLOP_DONE),
        2: (CallbackID.INPUT_VALUE, CallbackID.MONOFLOP_DONE),
        3: (CallbackID.INPUT_VALUE, CallbackID.MONOFLOP_DONE),
        4: (CallbackID.ALL_INPUT_VALUE,),
        5: (CallbackID.EDGE_COUNT,),
        6: (CallbackID.EDGE_COUNT,),
        7: (CallbackID.EDGE_COUNT,),
        8: (CallbackID.EDGE_COUNT,),
        9: (CallbackID.CAPTURE_INPUT,),
    }

    def __init__(self, uid: int, ipcon: IPConnectionAsync) -> None:
        """
        Creates an object with the unique device ID *uid* and adds it to
        the IP Connection *ipcon*.
        """
        super().__init__(self.DEVICE_DISPLAY_NAME, uid, ipcon)

        self.api_version = (2, 0, 0)
        # The callback configurations of the edge counters of the channels
        self.__edge_counters: dict[int, _EdgeCounter] = {channel: _EdgeCounter() for channel in range(4)}

    async def set_value(
        self, *, value: tuple[bool, bool, bool, bool] | list[bool], response_expected: bool = True
    ) -> None:
        """
        Sets the output value of all four channels. A value of *true* or *false* outputs
        logic 1 or logic 0 respectively on the corresponding channel.

        Use :func:`Set Selected Value` to change only one output channel state.

        For example: (True, True, False, False) will turn the channels 0-1 high and the
        channels 2-3 low.

        All running monoflop timers and PWMs will be aborted if this function is called.

        .. note::
         This function does nothing for channels that are configured as input. Pull-up
         resistors can be switched on with :func:`Set Configuration`.
        """
        await self.ipcon.send_request(
            device=self,
            function_id=FunctionID.SET_VALUE,
            data=pack_payload((list(map(bool, value)),), "4!"),
            response_expected=response_expected,
        )

    async def get_value(self) -> tuple[bool, bool, bool, bool]:
        """
        Returns the logic levels that are currently measured on the channels.
        This function works if the channel is configured as input as well as if it is
        configured as output.
        """
        _, payload = await self.ipcon.send_request(
            device=self, function_id=FunctionID.GET_VALUE, response_expected=True
        )
        return cast(tuple[bool, bool, bool, bool], unpack_payload(payload, "4!"))

    async def set_selected_value(self, *, channel: int, value: bool, response_expected: bool = True) -> None:
        """
        Sets the output value of a specific channel without affecting the other channels.

        A running monoflop timer or PWM for the specific channel will be aborted if this
        function is called.

        .. note::
         This function does nothing for channels that are configured as input. Pull-up
         resistors can be switched on with :func:`Set Configuration`.
        """
        if channel not in (0, 1, 2, 3):
            raise ValueError(f"Invalid argument: expected channel in (0, 1, 2, 3), got channel={channel!r}")

        await self.ipcon.send_request(
            device=self,
            function_id=FunctionID.SET_SELECTED_VALUE,
            data=pack_payload(
                (
                    channel,
                    bool(value),
                ),
                "B !",
            ),
            response_expected=response_expected,
        )

    async def set_configuration(
        self,
        *,
        channel: int,
        direction: Direction | str = Direction.IN,
        value: bool = True,
        response_expected: bool = True,
    ) -> None:
        """
        Configures the value and direction of a specific channel. Possible directions
        are 'i' and 'o' for input and output.

        If the direction is configured as output, the value is either high or low
        (set as *true* or *false*).

        If the direction is configured as input, the value is either pull-up or
        default (set as *true* or *false*).

        For example:

        * (0, 'i', true) will set channel 0 as input pull-up.
        * (1, 'i', false) will set channel 1 as input default (floating if nothing is connected).
        * (2, 'o', true) will set channel 2 as output high.
        * (3, 'o', false) will set channel 3 as output low.

        A running monoflop timer or PWM for the specific channel will be aborted if this
        function is called.
        """
        if channel not in (0, 1, 2, 3):
            raise ValueError(f"Invalid argument: expected channel in (0, 1, 2, 3), got channel={channel!r}")
        if not isinstance(direction, Direction):
            direction = Direction(direction)

        await self.ipcon.send_request(
            device=self,
            function_id=FunctionID.SET_CONFIGURATION,
            data=pack_payload(
                (
                    channel,
                    direction.value.encode("ascii"),
                    bool(value),
                ),
                "B c !",
            ),
            response_expected=response_expected,
        )

    async def get_configuration(self, *, channel: int) -> GetConfiguration:
        """
        Returns the channel configuration as set by :func:`Set Configuration`.
        """
        if channel not in (0, 1, 2, 3):
            raise ValueError(f"Invalid argument: expected channel in (0, 1, 2, 3), got channel={channel!r}")

        _, payload = await self.ipcon.send_request(
            device=self,
            function_id=FunctionID.GET_CONFIGURATION,
            data=pack_payload((int(channel),), "B"),
            response_expected=True,
        )
        direction, value = unpack_payload(payload, "c !")
        direction = Direction(direction)
        return GetConfiguration(direction, value)

    @override
    async def set_callback_configuration(  # pylint: disable=too-many-arguments,unused-argument
        self,
        *,
        sid: int,
        period: Duration = 0,
        value_has_to_change: bool = False,
        option: Threshold | str = Threshold.OFF,
        minimum: float | Decimal | None = None,
        maximum: float | Decimal | None = None,
        response_expected: bool = True,
    ) -> None:
        self._validate_sid(sid, range(4 + 1 + 4))

        if sid in range(4):
            await self.set_input_value_callback_configuration(
                channel=sid, period=period, value_has_to_change=value_has_to_change, response_expected=response_expected
            )
        elif sid == 4:
            await self.set_all_input_value_callback_configuration(
                period=period, value_has_to_change=value_has_to_change, response_expected=response_expected
            )
        else:  # The sids 5 to 8 are the edge counters of the channels
            await self.set_edge_count_callback_configuration(
                channel=sid - 5,
                period=period,
                value_has_to_change=value_has_to_change,
                response_expected=response_expected,
            )

    @override
    async def get_callback_configuration(self, *, sid: int) -> AdvancedCallbackConfiguration:
        self._validate_sid(sid, range(4 + 1 + 4))

        if sid in range(4):
            return AdvancedCallbackConfiguration(
                *(await self.get_input_value_callback_configuration(channel=sid)),
                option=None,
                minimum=None,
                maximum=None,
            )
        if sid == 4:
            return AdvancedCallbackConfiguration(
                *(await self.get_all_input_value_callback_configuration()), option=None, minimum=None, maximum=None
            )
        # The sids 5 to 8 are the edge counters of the channels
        return AdvancedCallbackConfiguration(
            *(await self.get_edge_count_callback_configuration(channel=sid - 5)),
            option=None,
            minimum=None,
            maximum=None,
        )

    async def set_input_value_callback_configuration(
        self,
        *,
        channel: int,
        period: Duration = 0,
        value_has_to_change: bool = False,
        response_expected: bool = True,
    ) -> None:
        """
        This callback can be configured per channel.

        The period is the period with which the :cb:`Input Value`
        callback is triggered periodically. A value of 0 turns the callback off.

        If the `value has to change`-parameter is set to true, the callback is only
        triggered after the value has changed. If the value didn't change within the
        period, the callback is triggered immediately on change.

        If it is set to false, the callback is continuously triggered with the period,
        independent of the value.
        """
        if channel not in (0, 1, 2, 3):
            raise ValueError(f"Invalid argument: expected channel in (0, 1, 2, 3), got channel={channel!r}")

        await self.ipcon.send_request(
            device=self,
            function_id=FunctionID.SET_INPUT_VALUE_CALLBACK_CONFIGURATION,
            data=pack_payload(
                (
                    channel,
                    seconds_to_ms(period),
                    bool(value_has_to_change),
                ),
                "B I !",
            ),
            response_expected=response_expected,
        )

    async def get_input_value_callback_configuration(self, *, channel: int) -> SimpleCallbackConfiguration:
        """
        Returns the callback configuration for the given channel as set by
        :func:`Set Input Value Callback Configuration`.
        """
        if channel not in (0, 1, 2, 3):
            raise ValueError(f"Invalid argument: expected channel in (0, 1, 2, 3), got channel={channel!r}")

        _, payload = await self.ipcon.send_request(
            device=self,
            function_id=FunctionID.GET_INPUT_VALUE_CALLBACK_CONFIGURATION,
            data=pack_payload((int(channel),), "B"),
            response_expected=True,
        )
        period, value_has_to_change = unpack_payload(payload, "I !")
        return SimpleCallbackConfiguration(ms_to_seconds(period), value_has_to_change)

    async def set_all_input_value_callback_configuration(
        self, *, period: Duration = 0, value_has_to_change: bool = False, response_expected: bool = True
    ) -> None:
        """
        The period is the period with which the :cb:`All Input Value`
        callback is triggered periodically. A value of 0 turns the callback off.

        If the `value has to change`-parameter is set to true, the callback is only
        triggered after the value has changed. If the value didn't change within the
        period, the callback is triggered immediately on change.

        If it is set to false, the callback is continuously triggered with the period,
        independent of the value.
        """
        await self.ipcon.send_request(
            device=self,
            function_id=FunctionID.SET_ALL_INPUT_VALUE_CALLBACK_CONFIGURATION,
            data=pack_payload(
                (
                    seconds_to_ms(period),
                    bool(value_has_to_change),
                ),
                "I !",
            ),
            response_expected=response_expected,
        )

    async def get_all_input_value_callback_configuration(self) -> SimpleCallbackConfiguration:
        """
        Returns the callback configuration as set by
        :func:`Set All Input Value Callback Configuration`.
        """
        _, payload = await self.ipcon.send_request(
            device=self, function_id=FunctionID.GET_ALL_INPUT_VALUE_CALLBACK_CONFIGURATION, response_expected=True
        )
        period, value_has_to_change = unpack_payload(payload, "I !")
        return SimpleCallbackConfiguration(ms_to_seconds(period), value_has_to_change)

    async def set_edge_count_callback_configuration(  # pylint: disable=unused-argument
        self,
        *,
        channel: int,
        period: Duration = 0,
        value_has_to_change: bool = False,
        response_expected: bool = True,
    ) -> None:
        """
        Configure the events of the edge counter of a channel. The Bricklet has no callback for the edge counters, so
        `read_events()` polls the counter every `period` and resets it with every reading, while the events of the
        edge counter are read. The payload of an event is the number of edges since the previous reading. The first
        reading only resets the counter, so the first event is available after `period` * 2.

        The counter is not polled, while nobody reads its events. All readers of a channel get the same events: the
        counter is polled once for all of them, so they do not take the edges away from each other. A reader, that is
        added later, gets the events from then on. A reader, that falls behind, does not lose events: they are kept
        until it reads them, like the callbacks of the other devices. An error of the connection, e.g. a
        `NotConnectedError`, is raised by `read_events()` of all readers.

        Parameters
        ----------
        channel: int
            The input channel used for edge counting. Must in range(0,3).
        period: Duration
            Time in s. A period of 0 stops the polling.
        value_has_to_change: bool
            If True, the event will be suppressed if there was no change
        response_expected: bool
            No effect. Parameter is used for compatibility with other callback configuration functions only.
        """
        if channel not in (0, 1, 2, 3):
            raise ValueError(f"Invalid argument: expected channel in (0, 1, 2, 3), got channel={channel!r}")
        if period < 0:
            raise ValueError(f"Invalid argument: expected period >= 0, got period={period!r}")

        counter = self.__edge_counters[channel]
        counter.period = Decimal(str(period))
        counter.value_has_to_change = value_has_to_change
        # Tell the reader, that the configuration has changed. It starts over with the new configuration.
        changed, counter.changed = counter.changed, asyncio.Event()
        changed.set()

    async def get_edge_count_callback_configuration(self, *, channel: int) -> SimpleCallbackConfiguration:
        """
        Returns the callback configuration as set by :func:`set_edge_count_callback_configuration`.
        """
        if channel not in (0, 1, 2, 3):
            raise ValueError(f"Invalid argument: expected channel in (0, 1, 2, 3), got channel={channel!r}")

        counter = self.__edge_counters[channel]
        return SimpleCallbackConfiguration(period=counter.period, value_has_to_change=counter.value_has_to_change)

    async def set_monoflop(self, *, channel: int, value: bool, time: Duration, response_expected: bool = True) -> None:
        """
        The first parameter is the desired state of the channel (*true* means output *high*
        and *false* means output *low*). The second parameter indicates the time in s that
        the channel should hold the state.

        If this function is called with the parameters (true, 1.5):
        The channel will turn on and in 1.5 s it will turn off again.

        A PWM for the selected channel will be aborted if this function is called.

        A monoflop can be used as a failsafe mechanism. For example: Lets assume you
        have a RS485 bus and a IO-4 Bricklet 2.0 is connected to one of the slave
        stacks. You can now call this function every second, with a time parameter
        of two seconds. The channel will be *high* all the time. If now the RS485
        connection is lost, the channel will turn *low* in at most two seconds.
        """
        if channel not in (0, 1, 2, 3):
            raise ValueError(f"Invalid argument: expected channel in (0, 1, 2, 3), got channel={channel!r}")

        await self.ipcon.send_request(
            device=self,
            function_id=FunctionID.SET_MONOFLOP,
            data=pack_payload(
                (
                    int(channel),
                    bool(value),
                    seconds_to_ms(time),
                ),
                "B ! I",
            ),
            response_expected=response_expected,
        )

    async def get_monoflop(self, *, channel: int) -> GetMonoflop:
        """
        Returns (for the given channel) the current value and the time as set by
        :func:`Set Monoflop` as well as the remaining time until the value flips.

        If the timer is not running currently, the remaining time will be returned
        as 0.
        """
        if channel not in (0, 1, 2, 3):
            raise ValueError(f"Invalid argument: expected channel in (0, 1, 2, 3), got channel={channel!r}")

        _, payload = await self.ipcon.send_request(
            device=self,
            function_id=FunctionID.GET_MONOFLOP,
            data=pack_payload((int(channel),), "B"),
            response_expected=True,
        )
        value, time, time_remaining = unpack_payload(payload, "! I I")
        return GetMonoflop(value, ms_to_seconds(time), ms_to_seconds(time_remaining))

    async def get_edge_count(self, *, channel: int, reset_counter: bool = False) -> int:
        """
        Returns the current value of the edge counter for the selected channel. You can
        configure the edges that are counted with :func:`Set Edge Count Configuration`.

        If you set the reset counter to *true*, the count is set back to 0
        directly after it is read.

        .. note::
         Calling this function is only allowed for channels configured as input.
        """
        if channel not in (0, 1, 2, 3):
            raise ValueError(f"Invalid argument: expected channel in (0, 1, 2, 3), got channel={channel!r}")

        _, payload = await self.ipcon.send_request(
            device=self,
            function_id=FunctionID.GET_EDGE_COUNT,
            data=pack_payload(
                (
                    int(channel),
                    bool(reset_counter),
                ),
                "B !",
            ),
            response_expected=True,
        )
        return cast(int, unpack_payload(payload, "I"))

    async def set_edge_count_configuration(
        self,
        *,
        channel: int,
        edge_type: EdgeType | int = EdgeType.RISING,
        debounce: Duration = Decimal("0.1"),
        response_expected: bool = True,
    ) -> None:
        """
        Configures the edge counter for a specific channel.

        The edge type parameter configures if rising edges, falling edges or
        both are counted if the channel is configured for input. Possible edge types are:

        * 0 = rising
        * 1 = falling
        * 2 = both

        Configuring an edge counter resets its value to 0.

        If you don't know what any of this means, just leave it at default. The
        default configuration is very likely OK for you.

        .. note::
         Calling this function is only allowed for channels configured as input.
        """
        if channel not in (0, 1, 2, 3):
            raise ValueError(f"Invalid argument: expected channel in (0, 1, 2, 3), got channel={channel!r}")
        if not isinstance(edge_type, EdgeType):
            edge_type = EdgeType(edge_type)

        await self.ipcon.send_request(
            device=self,
            function_id=FunctionID.SET_EDGE_COUNT_CONFIGURATION,
            data=pack_payload(
                (
                    int(channel),
                    edge_type.value,
                    seconds_to_ms(debounce),
                ),
                "B B B",
            ),
            response_expected=response_expected,
        )

    async def get_edge_count_configuration(self, *, channel: int) -> GetEdgeCountConfiguration:
        """
        Returns the edge type and debounce time for the selected channel as set by
        :func:`Set Edge Count Configuration`.

        .. note::
         Calling this function is only allowed for channels configured as input.
        """
        if channel not in (0, 1, 2, 3):
            raise ValueError(f"Invalid argument: expected channel in (0, 1, 2, 3), got channel={channel!r}")

        _, payload = await self.ipcon.send_request(
            device=self,
            function_id=FunctionID.GET_EDGE_COUNT_CONFIGURATION,
            data=pack_payload((int(channel),), "B"),
            response_expected=True,
        )
        edge_type, debounce = unpack_payload(payload, "B B")
        edge_type = EdgeType(edge_type)
        return GetEdgeCountConfiguration(edge_type, ms_to_seconds(debounce))

    async def set_pwm_configuration(
        self,
        *,
        channel: int,
        frequency: float | Decimal = 0,
        duty_cycle: float | Decimal = 0,
        response_expected: bool = True,
    ) -> None:
        """
        Activates a PWM for the given channel.

        You need to set the channel to output before you call this function, otherwise it will
        report an invalid parameter error. To turn the PWM off again, you can set the frequency to 0 or any other
        function that changes a value of the channel (e.g. :func:`Set Selected Value`).

        A running monoflop timer for the given channel will be aborted if this function
        is called.
        """
        if channel not in (0, 1, 2, 3):
            raise ValueError(f"Invalid argument: expected channel in (0, 1, 2, 3), got channel={channel!r}")

        await self.ipcon.send_request(
            device=self,
            function_id=FunctionID.SET_PWM_CONFIGURATION,
            data=pack_payload(
                (
                    int(channel),
                    FREQUENCY.from_si(frequency),
                    DUTY_CYCLE.from_si(duty_cycle),
                ),
                "B I H",
            ),
            response_expected=response_expected,
        )

    async def get_pwm_configuration(self, *, channel: int) -> GetPWMConfiguration:
        """
        Returns the PWM configuration as set by :func:`Set PWM Configuration`.
        """
        if channel not in (0, 1, 2, 3):
            raise ValueError(f"Invalid argument: expected channel in (0, 1, 2, 3), got channel={channel!r}")

        _, payload = await self.ipcon.send_request(
            device=self,
            function_id=FunctionID.GET_PWM_CONFIGURATION,
            data=pack_payload((int(channel),), "B"),
            response_expected=True,
        )
        frequency, duty_cycle = unpack_payload(payload, "I H")
        return GetPWMConfiguration(FREQUENCY.to_si(frequency), DUTY_CYCLE.to_si(duty_cycle))

    async def set_capture_input_callback_configuration(
        self, *, enable: bool, time_between_capture: Duration = Decimal("0.00005"), response_expected: bool = True
    ) -> None:
        """
        If `enable` is set to true, the :cb:`Capture Input` callback is started. The time between two samples is given
        by `time_between_capture` in s. It can be set from 20 µs to 65.535 ms in steps of 1 µs. For example: A time
        between capture of 50 µs corresponds to a sampling frequency of 20 kHz. The maximum sampling frequency is
        50 kHz.

        The events of the callback have the sid 9. Their payload are 64 bytes, see :cb:`Capture Input`.

        Note: When the :cb:`Capture Input` callback is activated, all other functions of the IO-4 Bricklet 2.0 stop
        working.

        .. versionadded:: 2.0.5$nbsp;(Plugin)
        """
        time_between_capture_raw = TIME_BETWEEN_CAPTURE.from_si(time_between_capture)
        if not 20 <= time_between_capture_raw <= 65535:
            raise ValueError(
                "Invalid argument: expected 20e-6 <= time_between_capture <= 65535e-6, "
                f"got time_between_capture={time_between_capture!r}"
            )

        await self.ipcon.send_request(
            device=self,
            function_id=FunctionID.SET_CAPTURE_INPUT_CALLBACK_CONFIGURATION,
            data=pack_payload((bool(enable), time_between_capture_raw), "! H"),
            response_expected=response_expected,
        )

    async def get_capture_input_callback_configuration(self) -> GetCaptureInputCallbackConfiguration:
        """
        Returns the callback configuration as set by :func:`Set Capture Input Callback Configuration`.

        .. versionadded:: 2.0.5$nbsp;(Plugin)
        """
        _, payload = await self.ipcon.send_request(
            device=self, function_id=FunctionID.GET_CAPTURE_INPUT_CALLBACK_CONFIGURATION, response_expected=True
        )
        enable, time_between_capture = unpack_payload(payload, "! H")
        return GetCaptureInputCallbackConfiguration(enable, TIME_BETWEEN_CAPTURE.to_si(time_between_capture))

    async def __poll_edge_counter(self, channel: int) -> None:
        """
        Poll the edge counter of a channel as configured by `set_edge_count_callback_configuration()` and pass its
        readings to the readers of its events. A new configuration is applied at once. This is the task of
        `__read_edge_counter()`, which runs while there is a reader. If it fails, the error is passed to the readers.

        Parameters
        ----------
        channel: int
            The channel of the edge counter
        """
        counter = self.__edge_counters[channel]
        try:
            while "not cancelled":
                # Get the event first. A configuration, that is set from now on, sets this event.
                changed = counter.changed
                period, value_has_to_change = float(counter.period), counter.value_has_to_change
                if period == 0:
                    await changed.wait()
                    continue
                previous_value: int | None = None
                synced = False  # The first reading only resets the counter of the Bricklet
                while not changed.is_set():
                    # The period includes the time of the request
                    next_reading = asyncio.get_running_loop().time() + period
                    try:
                        value = await self.get_edge_count(channel=channel, reset_counter=True)
                    except ValueError:
                        # Raised if the channel is set to output. The edge counter then stops without notice, until
                        # it is configured again.
                        await changed.wait()
                        break
                    if synced and not (value_has_to_change and previous_value == value):
                        previous_value = value
                        counter.publish(Event(self, sid=channel + 5, function_id=CallbackID.EDGE_COUNT, payload=value))
                    synced = True
                    try:
                        async with asyncio.timeout_at(next_reading):
                            await changed.wait()
                    except TimeoutError:
                        pass  # The period is over, read the counter again
        except Exception as exc:  # pylint: disable=broad-exception-caught  # Forwarded to the readers
            counter.publish(_Failure(exc))

    async def __read_edge_counter(self, channel: int) -> AsyncGenerator[Event, None]:
        """
        Yield the readings of the edge counter of a channel. The counter is polled by a task, that is shared by all
        readers of the channel, so they all get the same events. It is started with the first reader and stopped
        with the last one, so nothing is left behind, when the readers are closed. A reader, that is added later,
        gets the events from then on.

        Parameters
        ----------
        channel: int
            The channel of the edge counter

        Yields
        ------
        Event
            The number of edges since the previous reading

        Raises
        ------
        ConnectionError
            If the connection is lost
        """
        counter = self.__edge_counters[channel]
        queue: asyncio.Queue[Event | _Failure] = asyncio.Queue()
        counter.readers.add(queue)
        if counter.poller is None or counter.poller.done():  # A poller, that is done, has failed
            counter.poller = asyncio.create_task(self.__poll_edge_counter(channel))
        try:
            while "not cancelled":
                item = await queue.get()
                if isinstance(item, _Failure):
                    raise item.exception
                yield item
        finally:
            counter.readers.discard(queue)
            if not counter.readers and counter.poller is not None:
                # Forget the poller before waiting for it, so a new reader does not rely on a poller, that is ending
                poller, counter.poller = counter.poller, None
                poller.cancel()
                await asyncio.gather(poller, return_exceptions=True)

    async def __read_callback_events(  # pylint: disable=too-many-branches
        self,
        events: set[CallbackID],
        sids: tuple[int, ...] | list[int],
    ) -> AsyncGenerator[Event, None]:
        """
        This functions connects to the ip connection and retrieves callback events for a given list of events or sids.
        The callback must be enabled prior to registering to this generator.

        Parameters
        ----------
        events: set of CallbackID
            Any value of CallbackID.INPUT_VALUE, CallbackID.ALL_INPUT_VALUE or CallbackID.MONOFLOP_DONE. Other values
            in the set will be ignored.
        sids: tuple or list of int
            A tuple with ints in range of range(4). Other sids will be ignored.

        Yields
        -------
        Event
            Events matching the desired sid/event filters

        """
        if not events and not sids:
            return

        async for header, payload in super()._read_events():
            if header.function_id not in CallbackID:
                # Not a callback of this device. Drop the packet.
                continue
            function_id = CallbackID(header.function_id)

            if function_id is CallbackID.INPUT_VALUE:
                sid, value_has_changed, value = unpack_payload(payload, self.CALLBACK_FORMATS[function_id])
                if function_id in events or sid in sids:
                    yield Event(self, sid, function_id, value, value_has_changed)
                    continue
            elif function_id is CallbackID.MONOFLOP_DONE:
                sid, value = unpack_payload(payload, self.CALLBACK_FORMATS[function_id])
                if function_id in events or sid in sids:
                    yield Event(self, sid, function_id, value)
                    continue
            elif function_id is CallbackID.CAPTURE_INPUT:
                # A stream of the inputs encoded as bitmasks. There are two samples per byte (128 samples per callback)
                if function_id in events or 9 in sids:
                    yield Event(
                        self, 9, function_id, bytes(unpack_payload(payload, self.CALLBACK_FORMATS[function_id]))
                    )
            elif function_id is CallbackID.ALL_INPUT_VALUE:
                changed_sids, values = unpack_payload(payload, self.CALLBACK_FORMATS[function_id])
                if function_id in events or 4 in sids:
                    # Use a special sid for the CallbackID.ALL_INPUT_VALUE, because it returns a tuple
                    yield Event(self, 4, function_id, values, changed_sids)
                for sid in sids:
                    if sid in range(4):
                        yield Event(self, sid, function_id, values[sid], changed_sids[sid])

    @override
    async def read_events(
        self,
        events: Sequence[int | CallbackID] | None = None,
        sids: Sequence[int] | None = None,
    ) -> AsyncGenerator[Event, None]:
        if not (events is None or sids is None):
            raise ValueError(
                f"Invalid argument: expected events is None or sids is None, got events={events!r}, sids={sids!r}"
            )

        sids = tuple() if sids is None else sids

        registered_edge_count_sids = tuple(sid for sid in sids if sid in range(5, 5 + 4))
        registered_callback_events: set[CallbackID] = set()

        if events:
            for event in events:
                event = self.CallbackID(event)
                # CallbackID.PULSE_COUNT is not a regular callback, so it must be treated special
                if event != CallbackID.EDGE_COUNT:
                    registered_callback_events.add(event)
                else:
                    registered_edge_count_sids = tuple(range(5, 5 + 4))
        registered_callback_sids = tuple(sid for sid in sids if sid in (0, 1, 2, 3, 4, 9))

        # register all callback events if no specific filter is given
        if not events and not sids:
            registered_callback_events = set(self.CALLBACK_FORMATS.keys())
            registered_edge_count_sids = tuple(range(5, 5 + 4))

        async for res in join(
            self.__read_callback_events(registered_callback_events, registered_callback_sids),
            *(self.__read_edge_counter(sid - 5) for sid in registered_edge_count_sids),
        ):
            yield res
