"""Tests for the RGB LED Bricklet 2.0. Generated from the Tinkerforge API definitions."""

# pylint: disable=duplicate-code,too-many-lines,line-too-long,unused-import

from decimal import Decimal
from typing import Any

from tinkerforge_async.bricklet_rgb_led_v2 import BrickletRGBLEDV2, GetRGBValue
from tinkerforge_async.devices import ThresholdOption as Threshold

from .device_tests import DeviceTests
from .fake_connection import Arguments, Call, chunk, read_events, request, run, summary

DEVICE = BrickletRGBLEDV2
FunctionID = BrickletRGBLEDV2.FunctionID
CallbackID = BrickletRGBLEDV2.CallbackID

# The function and callback ids of the official Tinkerforge Python bindings 2.1.32
OFFICIAL_FUNCTION_IDS: dict[str, int] = {"SET_RGB_VALUE": 1, "GET_RGB_VALUE": 2}
OFFICIAL_CALLBACK_IDS: dict[str, int] = {}

CALLS: list[Call] = [
    Call("set_rgb_value", FunctionID.SET_RGB_VALUE, {"r": 3, "g": 3, "b": 3}, sent=("B B B", (3, 3, 3))),
    Call(
        "set_rgb_value",
        FunctionID.SET_RGB_VALUE,
        {"r": 3, "g": 3, "b": 3, "response_expected": False},
        sent=("B B B", (3, 3, 3)),
        response_expected=False,
    ),
    Call("get_rgb_value", FunctionID.GET_RGB_VALUE, (), reply=("B B B", (3, 4, 5)), result=GetRGBValue(3, 4, 5)),
]

REJECTED: list[tuple[str, Arguments]] = [
    ("set_rgb_value", {"r": 256, "g": 3, "b": 3}),
    ("set_rgb_value", {"r": 3, "g": 256, "b": 3}),
    ("set_rgb_value", {"r": 3, "g": 3, "b": 256}),
]


def test_identity(device: BrickletRGBLEDV2) -> None:
    """The device knows who it is."""
    assert device.DEVICE_IDENTIFIER.value == 2127
    assert device.get_api_version() == (2, 0, 0)
    assert str(device).startswith("RGB LED Bricklet 2.0 with uid 12345")


def test_ids_match_the_official_bindings() -> None:
    """The ids of all functions and callbacks, that the official bindings know, are the same."""
    for name, value in OFFICIAL_FUNCTION_IDS.items():
        assert FunctionID.__members__[name].value == value, name
    for name, value in OFFICIAL_CALLBACK_IDS.items():
        name = name.removesuffix("_LOW_LEVEL") if name not in CallbackID.__members__ else name
        assert CallbackID.__members__[name].value == value, name


class TestRequests(DeviceTests):
    """The requests of the table `CALLS` and the invalid arguments of the table `REJECTED`."""
