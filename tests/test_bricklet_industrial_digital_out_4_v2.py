"""Tests for the Industrial Digital Out 4 Bricklet 2.0. Generated from the Tinkerforge API definitions."""

# pylint: disable=duplicate-code,too-many-lines,line-too-long,unused-import

from decimal import Decimal
from typing import Any

from tinkerforge_async.bricklet_industrial_digital_out_4_v2 import (
    BrickletIndustrialDigitalOut4V2,
    GetMonoflop,
    GetPWMConfiguration,
)
from tinkerforge_async.devices import ThresholdOption as Threshold

from .device_tests import DeviceTests
from .fake_connection import Arguments, Call, FakeConnection, chunk, read_events, request, run, summary

DEVICE = BrickletIndustrialDigitalOut4V2
FunctionID = BrickletIndustrialDigitalOut4V2.FunctionID
CallbackID = BrickletIndustrialDigitalOut4V2.CallbackID

# The function and callback ids of the official Tinkerforge Python bindings 2.1.32
OFFICIAL_FUNCTION_IDS: dict[str, int] = {
    "SET_VALUE": 1,
    "GET_VALUE": 2,
    "SET_SELECTED_VALUE": 3,
    "SET_MONOFLOP": 4,
    "GET_MONOFLOP": 5,
    "SET_CHANNEL_LED_CONFIG": 7,
    "GET_CHANNEL_LED_CONFIG": 8,
    "SET_PWM_CONFIGURATION": 9,
    "GET_PWM_CONFIGURATION": 10,
}
OFFICIAL_CALLBACK_IDS: dict[str, int] = {"MONOFLOP_DONE": 6}

CALLS: list[Call] = [
    Call(
        "set_value",
        FunctionID.SET_VALUE,
        {"value": [i % 2 == 0 for i in range(4)]},
        sent=("4!", ([i % 2 == 0 for i in range(4)],)),
    ),
    Call(
        "set_value",
        FunctionID.SET_VALUE,
        {"value": [i % 2 == 0 for i in range(4)], "response_expected": False},
        sent=("4!", ([i % 2 == 0 for i in range(4)],)),
        response_expected=False,
    ),
    Call(
        "get_value",
        FunctionID.GET_VALUE,
        (),
        reply=("4!", ([i % 2 == 0 for i in range(4)],)),
        result=tuple(i % 2 == 0 for i in range(4)),
    ),
    Call("set_selected_value", FunctionID.SET_SELECTED_VALUE, {"channel": 3, "value": True}, sent=("B !", (3, True))),
    Call(
        "set_selected_value",
        FunctionID.SET_SELECTED_VALUE,
        {"channel": 3, "value": True, "response_expected": False},
        sent=("B !", (3, True)),
        response_expected=False,
    ),
    Call(
        "set_monoflop",
        FunctionID.SET_MONOFLOP,
        {"channel": 3, "value": True, "time": Decimal("0.003")},
        sent=("B ! I", (3, True, 3)),
    ),
    Call(
        "set_monoflop",
        FunctionID.SET_MONOFLOP,
        {"channel": 3, "value": True, "time": Decimal("0.003"), "response_expected": False},
        sent=("B ! I", (3, True, 3)),
        response_expected=False,
    ),
    Call(
        "get_monoflop",
        FunctionID.GET_MONOFLOP,
        {"channel": 3},
        sent=("B", (3,)),
        reply=("! I I", (True, 4, 5)),
        result=GetMonoflop(True, Decimal("0.004"), Decimal("0.005")),
    ),
    Call(
        "set_channel_led_config",
        FunctionID.SET_CHANNEL_LED_CONFIG,
        {"channel": 3, "config": DEVICE.ChannelLEDConfig.SHOW_CHANNEL_STATUS},
        sent=("B B", (3, 3)),
    ),
    Call(
        "set_channel_led_config",
        FunctionID.SET_CHANNEL_LED_CONFIG,
        {"channel": 3, "config": DEVICE.ChannelLEDConfig.SHOW_CHANNEL_STATUS, "response_expected": False},
        sent=("B B", (3, 3)),
        response_expected=False,
    ),
    Call(
        "get_channel_led_config",
        FunctionID.GET_CHANNEL_LED_CONFIG,
        {"channel": 3},
        sent=("B", (3,)),
        reply=("B", (3,)),
        result=DEVICE.ChannelLEDConfig.SHOW_CHANNEL_STATUS,
    ),
    Call(
        "set_pwm_configuration",
        FunctionID.SET_PWM_CONFIGURATION,
        {"channel": 3, "frequency": Decimal("0.3"), "duty_cycle": Decimal("0.03")},
        sent=("B I H", (3, 3, 3)),
    ),
    Call(
        "set_pwm_configuration",
        FunctionID.SET_PWM_CONFIGURATION,
        {"channel": 3, "frequency": Decimal("0.3"), "duty_cycle": Decimal("0.03"), "response_expected": False},
        sent=("B I H", (3, 3, 3)),
        response_expected=False,
    ),
    Call(
        "get_pwm_configuration",
        FunctionID.GET_PWM_CONFIGURATION,
        {"channel": 3},
        sent=("B", (3,)),
        reply=("I H", (3, 4)),
        result=GetPWMConfiguration(Decimal("0.3"), Decimal("0.04")),
    ),
]

REJECTED: list[tuple[str, Arguments]] = [
    ("set_value", {"value": ([i % 2 == 0 for i in range(4)])[:-1]}),
    ("set_selected_value", {"channel": 4, "value": True}),
    ("set_monoflop", {"channel": 4, "value": True, "time": Decimal("0.003")}),
    ("set_monoflop", {"channel": 3, "value": True, "time": Decimal("4294967.296")}),
    ("get_monoflop", {"channel": 4}),
    ("set_channel_led_config", {"channel": 4, "config": DEVICE.ChannelLEDConfig.SHOW_CHANNEL_STATUS}),
    ("set_channel_led_config", {"channel": 3, "config": 12345}),
    ("get_channel_led_config", {"channel": 4}),
    ("set_pwm_configuration", {"channel": 4, "frequency": Decimal("0.3"), "duty_cycle": Decimal("0.03")}),
    ("set_pwm_configuration", {"channel": 3, "frequency": Decimal("429496729.6"), "duty_cycle": Decimal("0.03")}),
    ("set_pwm_configuration", {"channel": 3, "frequency": Decimal("0.3"), "duty_cycle": Decimal("100.01")}),
    ("get_pwm_configuration", {"channel": 4}),
]


def test_identity(device: BrickletIndustrialDigitalOut4V2) -> None:
    """The device knows who it is."""
    assert device.DEVICE_IDENTIFIER.value == 2124
    assert device.get_api_version() == (2, 0, 0)
    assert str(device).startswith("Industrial Digital Out 4 Bricklet 2.0 with uid 12345")


def test_ids_match_the_official_bindings() -> None:
    """The ids of all functions and callbacks, that the official bindings know, are the same."""
    for name, value in OFFICIAL_FUNCTION_IDS.items():
        assert FunctionID.__members__[name].value == value, name
    for name, value in OFFICIAL_CALLBACK_IDS.items():
        name = name.removesuffix("_LOW_LEVEL") if name not in CallbackID.__members__ else name
        assert CallbackID.__members__[name].value == value, name


class TestRequests(DeviceTests):
    """The requests of the table `CALLS` and the invalid arguments of the table `REJECTED`."""


def test_callback_monoflop_done(device: BrickletIndustrialDigitalOut4V2, connection: FakeConnection) -> None:
    """The callback MONOFLOP_DONE is converted to an event."""
    connection.callback(CallbackID.MONOFLOP_DONE, "B !", *(3, True))
    assert summary(read_events(device)) == [(3, CallbackID.MONOFLOP_DONE, True)]
