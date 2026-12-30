"""Tests for the tables of channels, that describe the sids of a device."""

# pylint: disable=protected-access

import asyncio
import inspect
from collections.abc import Callable, Coroutine
from decimal import Decimal
from enum import Enum
from typing import Any
from unittest.mock import AsyncMock, Mock, patch

import pytest

from tinkerforge_async.devices import (
    AdvancedCallbackConfiguration,
    Channel,
    ChannelConfiguration,
    Device,
    InvalidSidError,
    SimpleCallbackConfiguration,
    ThresholdOption,
)

from .device_tests import RegisteredDevice, registered_devices


def devices_with_channels() -> list[RegisteredDevice]:
    """All registered devices, that describe their sids in a table of channels."""
    return sorted((cls for cls in registered_devices() if cls.CHANNELS), key=lambda cls: cls.__name__)


DEVICES = devices_with_channels()


def methods(configuration: ChannelConfiguration) -> list[str]:
    """The names of the methods of a device, that configure the channel."""
    if configuration.split:
        return [
            f"{action}_{configuration.name}_callback_{what}"
            for action in ("set", "get")
            for what in ("period", "threshold")
        ]
    return [f"{action}_{configuration.name}_callback_configuration" for action in ("set", "get")]


def test_the_tables_are_used_by_all_the_devices_with_sids() -> None:
    """
    Guard against a device that is not converted. Devices with a bitmask or polled counters (IO-16, IO-4 2.0) have no
    table. 111 of the generated devices have callbacks and therefore a table.
    """
    assert len(DEVICES) == 22 + 111


@pytest.mark.parametrize("device_class", DEVICES, ids=lambda cls: cls.__name__)
def test_table_is_consistent_with_the_device(device_class: RegisteredDevice) -> None:
    """All methods and callbacks, that the table refers to, exist. The methods take the argument of the channel."""
    sids = [channel.sid for channel in device_class.CHANNELS]
    assert len(set(sids)) == len(sids)
    for channel in device_class.CHANNELS:
        if channel.getter is not None:
            inspect.signature(getattr(device_class, channel.getter)).bind(device_class, **channel.arguments)
        for callback_id in channel.callbacks:
            assert callback_id in device_class.CALLBACK_FORMATS
        if channel.configuration is not None:
            for name in (
                methods(channel.configuration)
                if channel.configuration.split
                else [
                    f"set_{channel.configuration.name}_callback_configuration",
                    f"get_{channel.configuration.name}_callback_configuration",
                ]
            ):
                inspect.signature(getattr(device_class, name)).bind_partial(device_class, **channel.arguments)


@pytest.mark.parametrize("device_class", DEVICES, ids=lambda cls: cls.__name__)
def test_sid_to_callback_is_generated_from_the_table(device_class: RegisteredDevice) -> None:
    """The callbacks of a sid are taken from the table and every callback belongs to a sid."""
    assert dict(device_class.SID_TO_CALLBACK) == {channel.sid: channel.callbacks for channel in device_class.CHANNELS}
    assigned = {callback for callbacks in device_class.SID_TO_CALLBACK.values() for callback in callbacks}
    assert assigned == set(device_class.CALLBACK_FORMATS)


@pytest.mark.parametrize("device_class", DEVICES, ids=lambda cls: cls.__name__)
def test_channel_getters_are_called_by_get_value(device_class: RegisteredDevice) -> None:
    """Every channel with a getter can be read via _get_value(), and via get_value(sid=...) where defined."""
    device = device_class(12345, Mock())
    get_value = getattr(device, "get_value", None)
    has_sid_get_value = get_value is not None and "sid" in inspect.signature(get_value).parameters

    for channel in device_class.CHANNELS:
        if channel.getter is None:
            continue
        expected_result = object()
        with patch.object(device, channel.getter, new=AsyncMock(return_value=expected_result)) as mocked:
            assert asyncio.run(device._get_value(sid=channel.sid)) is expected_result
            mocked.assert_awaited_once_with(**channel.arguments)
            if get_value is not None and has_sid_get_value:
                mocked.reset_mock()
                assert asyncio.run(get_value(sid=channel.sid)) is expected_result
                mocked.assert_awaited_once_with(**channel.arguments)


class Callback(Enum):
    """The callbacks of the toy device"""

    VALUE = 1


class Toy(Device):
    """A device with all kinds of channels, that records the calls instead of sending requests."""

    CHANNELS = (
        Channel(0, "get_split", (Callback.VALUE,), ChannelConfiguration("split", split=True, default=5)),
        Channel(1, "get_combined", (), ChannelConfiguration("combined")),
        Channel(2, "get_indexed", (), ChannelConfiguration("indexed"), index=7, index_name="output"),
        Channel(3, "get_plain", (), ChannelConfiguration("plain", thresholds=False, wrap_advanced=True)),
        Channel(4, None, ()),
        Channel(5, "get_unconfigurable", ()),
    )

    def __init__(self) -> None:
        super().__init__("Toy", 1, Mock())
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def __getattr__(self, name: str) -> Callable[..., Coroutine[Any, Any, Any]]:
        if name.startswith("_"):
            raise AttributeError(name)

        async def record(**arguments: Any) -> Any:
            self.calls.append((name, arguments))
            if name == "get_plain_callback_configuration":
                return SimpleCallbackConfiguration(Decimal(3), True)
            if name.endswith("_callback_configuration"):
                return AdvancedCallbackConfiguration(Decimal(1), False, ThresholdOption.OFF, Decimal(0), Decimal(0))
            if name.endswith("_callback_period"):
                return Decimal(2)
            if name.endswith("_callback_threshold"):
                return ThresholdOption.OFF, Decimal(0), Decimal(0)
            return name

        return record


def test_sid_to_callback_of_a_class_without_table_is_untouched() -> None:
    """Only classes that define CHANNELS get a generated SID_TO_CALLBACK."""

    class Manual(Device):
        """A device with a hand written table"""

        SID_TO_CALLBACK = {0: ("a",)}

    assert Manual.SID_TO_CALLBACK == {0: ("a",)}
    assert Toy.SID_TO_CALLBACK == {0: (Callback.VALUE,), 1: (), 2: (), 3: (), 4: (), 5: ()}


def test_get_value_calls_the_getter_with_the_index() -> None:
    """The getter is called, with the index if there is one. Channels without a getter are rejected."""
    toy = Toy()
    assert asyncio.run(toy._get_value(sid=0)) == "get_split"
    assert asyncio.run(toy._get_value(sid=2)) == "get_indexed"
    assert toy.calls == [("get_split", {}), ("get_indexed", {"output": 7})]
    with pytest.raises(InvalidSidError):
        asyncio.run(toy._get_value(sid=4))
    with pytest.raises(InvalidSidError):
        asyncio.run(toy._get_value(sid=6))


def test_split_configuration_sets_period_and_threshold_with_the_default() -> None:
    """The default of the channel is used for a missing minimum and maximum."""
    toy = Toy()
    asyncio.run(
        toy._set_callback_configuration(
            sid=0,
            period=2,
            value_has_to_change=False,
            option=ThresholdOption.INSIDE,
            minimum=None,
            maximum=9,
            response_expected=False,
        )
    )
    assert toy.calls == [
        ("set_split_callback_period", {"period": 2, "response_expected": False}),
        (
            "set_split_callback_threshold",
            {"option": ThresholdOption.INSIDE, "minimum": 5, "maximum": 9, "response_expected": False},
        ),
    ]


def test_combined_and_indexed_configuration() -> None:
    """A combined configuration is set by one call. The index is passed by its name."""
    toy = Toy()
    asyncio.run(
        toy._set_callback_configuration(
            sid=1,
            period=2,
            value_has_to_change=True,
            option=ThresholdOption.INSIDE,
            minimum=3,
            maximum=4,
            response_expected=True,
        )
    )
    asyncio.run(toy._set_callback_configuration(sid=2, period=2, value_has_to_change=True))
    assert toy.calls == [
        (
            "set_combined_callback_configuration",
            {
                "period": 2,
                "value_has_to_change": True,
                "option": ThresholdOption.INSIDE,
                "minimum": 3,
                "maximum": 4,
                "response_expected": True,
            },
        ),
        (
            "set_indexed_callback_configuration",
            {
                "output": 7,
                "period": 2,
                "value_has_to_change": True,
                "option": ThresholdOption.OFF,
                "minimum": 0,
                "maximum": 0,
                "response_expected": True,
            },
        ),
    ]


def test_configuration_without_thresholds_ignores_them() -> None:
    """Only the period and value_has_to_change are set. The result has no thresholds."""
    toy = Toy()
    asyncio.run(
        toy._set_callback_configuration(
            sid=3,
            period=2,
            value_has_to_change=True,
            option=ThresholdOption.INSIDE,
            minimum=3,
            maximum=4,
            response_expected=False,
        )
    )
    assert toy.calls == [
        ("set_plain_callback_configuration", {"period": 2, "value_has_to_change": True, "response_expected": False})
    ]
    result = asyncio.run(toy._get_callback_configuration(sid=3))
    assert result == AdvancedCallbackConfiguration(Decimal(3), True, None, None, None)


def test_split_configuration_is_returned_as_advanced_configuration() -> None:
    """The period and threshold of old devices are combined. They have no value_has_to_change option."""
    toy = Toy()
    result = asyncio.run(toy._get_callback_configuration(sid=0))
    assert result == AdvancedCallbackConfiguration(Decimal(2), True, ThresholdOption.OFF, Decimal(0), Decimal(0))


@pytest.mark.parametrize("sid", [4, 5, 6])
def test_channels_without_configuration_are_rejected(sid: int) -> None:
    """Only channels with a configuration can be configured."""
    toy = Toy()
    with pytest.raises(InvalidSidError):
        asyncio.run(toy._set_callback_configuration(sid=sid))
    with pytest.raises(InvalidSidError):
        asyncio.run(toy._get_callback_configuration(sid=sid))


async def configure_and_read_back(
    device: Device, sid: int
) -> AdvancedCallbackConfiguration | SimpleCallbackConfiguration:
    """Configure a channel and read the configuration back. Typed as `Device`, like code that handles any device."""
    await device.set_callback_configuration(
        sid=sid, period=2, value_has_to_change=True, option=ThresholdOption.INSIDE, minimum=3, maximum=4
    )
    return await device.get_callback_configuration(sid=sid)


def test_the_public_methods_of_device_use_the_table() -> None:
    """Device.set_callback_configuration() and Device.get_callback_configuration() work on the table of channels."""
    toy = Toy()
    result = asyncio.run(configure_and_read_back(toy, 1))
    assert toy.calls == [
        (
            "set_combined_callback_configuration",
            {
                "period": 2,
                "value_has_to_change": True,
                "option": ThresholdOption.INSIDE,
                "minimum": 3,
                "maximum": 4,
                "response_expected": True,
            },
        ),
        ("get_combined_callback_configuration", {}),
    ]
    assert result == AdvancedCallbackConfiguration(Decimal(1), False, ThresholdOption.OFF, Decimal(0), Decimal(0))


@pytest.mark.parametrize("sid", [4, 6])
def test_the_public_methods_of_device_reject_invalid_sids(sid: int) -> None:
    """A sid without a callback configuration or without a channel raises an InvalidSidError."""
    toy = Toy()
    with pytest.raises(InvalidSidError):
        asyncio.run(toy.set_callback_configuration(sid=sid))
    with pytest.raises(InvalidSidError):
        asyncio.run(toy.get_callback_configuration(sid=sid))
    assert not toy.calls
