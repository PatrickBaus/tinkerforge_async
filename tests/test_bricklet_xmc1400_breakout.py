"""Tests for the XMC1400 Breakout Bricklet. Generated from the Tinkerforge API definitions."""

# pylint: disable=duplicate-code,too-many-lines,line-too-long,unused-import

from decimal import Decimal
from typing import Any

from tinkerforge_async.bricklet_xmc1400_breakout import BrickletXMC1400Breakout
from tinkerforge_async.devices import AdvancedCallbackConfiguration, SimpleCallbackConfiguration
from tinkerforge_async.devices import ThresholdOption as Threshold

from .device_tests import DeviceTests
from .fake_connection import Arguments, Call, FakeConnection, chunk, read_events, request, run, summary

DEVICE = BrickletXMC1400Breakout
FunctionID = BrickletXMC1400Breakout.FunctionID
CallbackID = BrickletXMC1400Breakout.CallbackID

# The function and callback ids of the official Tinkerforge Python bindings 2.1.32
OFFICIAL_FUNCTION_IDS: dict[str, int] = {
    "SET_GPIO_CONFIG": 1,
    "GET_GPIO_INPUT": 2,
    "SET_ADC_CHANNEL_CONFIG": 3,
    "GET_ADC_CHANNEL_CONFIG": 4,
    "GET_ADC_CHANNEL_VALUE": 5,
    "GET_ADC_VALUES": 6,
    "SET_ADC_VALUES_CALLBACK_CONFIGURATION": 7,
    "GET_ADC_VALUES_CALLBACK_CONFIGURATION": 8,
    "GET_COUNT": 10,
    "SET_COUNT_CALLBACK_CONFIGURATION": 11,
    "GET_COUNT_CALLBACK_CONFIGURATION": 12,
}
OFFICIAL_CALLBACK_IDS: dict[str, int] = {"ADC_VALUES": 9, "COUNT": 13}

CALLS: list[Call] = [
    Call(
        "set_gpio_config",
        FunctionID.SET_GPIO_CONFIG,
        {
            "port": 3,
            "pin": 3,
            "mode": DEVICE.GPIOMode.OUTPUT_OPEN_DRAIN,
            "input_hysteresis": DEVICE.GPIOInputHysteresis.LARGE,
            "output_level": True,
        },
        sent=("B B B B !", (3, 3, 9, 4, True)),
    ),
    Call(
        "set_gpio_config",
        FunctionID.SET_GPIO_CONFIG,
        {
            "port": 3,
            "pin": 3,
            "mode": DEVICE.GPIOMode.OUTPUT_OPEN_DRAIN,
            "input_hysteresis": DEVICE.GPIOInputHysteresis.LARGE,
            "output_level": True,
            "response_expected": False,
        },
        sent=("B B B B !", (3, 3, 9, 4, True)),
        response_expected=False,
    ),
    Call(
        "get_gpio_input",
        FunctionID.GET_GPIO_INPUT,
        {"port": 3, "pin": 3},
        sent=("B B", (3, 3)),
        reply=("!", (True,)),
        result=True,
    ),
    Call(
        "set_adc_channel_config",
        FunctionID.SET_ADC_CHANNEL_CONFIG,
        {"channel": 3, "enable": True},
        sent=("B !", (3, True)),
    ),
    Call(
        "set_adc_channel_config",
        FunctionID.SET_ADC_CHANNEL_CONFIG,
        {"channel": 3, "enable": True, "response_expected": False},
        sent=("B !", (3, True)),
        response_expected=False,
    ),
    Call(
        "get_adc_channel_config",
        FunctionID.GET_ADC_CHANNEL_CONFIG,
        {"channel": 3},
        sent=("B", (3,)),
        reply=("!", (True,)),
        result=True,
    ),
    Call(
        "get_adc_channel_value",
        FunctionID.GET_ADC_CHANNEL_VALUE,
        {"channel": 3},
        sent=("B", (3,)),
        reply=("H", (3,)),
        result=3,
    ),
    Call("get_adc_values", FunctionID.GET_ADC_VALUES, (), reply=("8H", ([3] * 8,)), result=(3,) * 8),
    Call(
        "set_adc_values_callback_configuration",
        FunctionID.SET_ADC_VALUES_CALLBACK_CONFIGURATION,
        {"period": Decimal("0.003"), "value_has_to_change": True},
        sent=("I !", (3, True)),
    ),
    Call(
        "set_adc_values_callback_configuration",
        FunctionID.SET_ADC_VALUES_CALLBACK_CONFIGURATION,
        {"period": Decimal("0.003"), "value_has_to_change": True, "response_expected": False},
        sent=("I !", (3, True)),
        response_expected=False,
    ),
    Call(
        "get_adc_values_callback_configuration",
        FunctionID.GET_ADC_VALUES_CALLBACK_CONFIGURATION,
        (),
        reply=("I !", (3, True)),
        result=SimpleCallbackConfiguration(Decimal("0.003"), True),
    ),
    Call("get_count", FunctionID.GET_COUNT, (), reply=("I", (3,)), result=3),
    Call(
        "set_count_callback_configuration",
        FunctionID.SET_COUNT_CALLBACK_CONFIGURATION,
        {"period": Decimal("0.003"), "value_has_to_change": True, "option": "o", "minimum": 3, "maximum": 3},
        sent=("I ! c I I", (3, True, "o", 3, 3)),
    ),
    Call(
        "set_count_callback_configuration",
        FunctionID.SET_COUNT_CALLBACK_CONFIGURATION,
        {
            "period": Decimal("0.003"),
            "value_has_to_change": True,
            "option": "o",
            "minimum": 3,
            "maximum": 3,
            "response_expected": False,
        },
        sent=("I ! c I I", (3, True, "o", 3, 3)),
        response_expected=False,
    ),
    Call(
        "get_count_callback_configuration",
        FunctionID.GET_COUNT_CALLBACK_CONFIGURATION,
        (),
        reply=("I ! c I I", (3, True, "o", 6, 7)),
        result=AdvancedCallbackConfiguration(Decimal("0.003"), True, Threshold.OUTSIDE, Decimal("6"), Decimal("7")),
    ),
    Call("get_value", FunctionID.GET_ADC_VALUES, {"sid": 0}, reply=("8H", ([3] * 8,)), result=(3,) * 8),
    Call(
        "set_callback_configuration",
        FunctionID.SET_ADC_VALUES_CALLBACK_CONFIGURATION,
        {"sid": 0, "period": 1, "value_has_to_change": True},
        sent=("I !", (1000, True)),
    ),
    Call(
        "get_callback_configuration",
        FunctionID.GET_ADC_VALUES_CALLBACK_CONFIGURATION,
        {"sid": 0},
        reply=("I !", (1000, True)),
        result=AdvancedCallbackConfiguration(Decimal(1), True, None, None, None),
    ),
    Call("get_value", FunctionID.GET_COUNT, {"sid": 1}, reply=("I", (3,)), result=3),
    Call(
        "set_callback_configuration",
        FunctionID.SET_COUNT_CALLBACK_CONFIGURATION,
        {"sid": 1, "period": 1, "value_has_to_change": True, "option": Threshold.OUTSIDE, "minimum": 3, "maximum": 4},
        sent=("I ! c I I", (1000, True, "o", 3, 4)),
    ),
    Call(
        "get_callback_configuration",
        FunctionID.GET_COUNT_CALLBACK_CONFIGURATION,
        {"sid": 1},
        reply=("I ! c I I", (1000, True, "o", 3, 4)),
        result=AdvancedCallbackConfiguration(Decimal(1), True, Threshold.OUTSIDE, Decimal("3"), Decimal("4")),
    ),
]

REJECTED: list[tuple[str, Arguments]] = [
    (
        "set_gpio_config",
        {
            "port": 5,
            "pin": 3,
            "mode": DEVICE.GPIOMode.OUTPUT_OPEN_DRAIN,
            "input_hysteresis": DEVICE.GPIOInputHysteresis.LARGE,
            "output_level": True,
        },
    ),
    (
        "set_gpio_config",
        {
            "port": 3,
            "pin": 256,
            "mode": DEVICE.GPIOMode.OUTPUT_OPEN_DRAIN,
            "input_hysteresis": DEVICE.GPIOInputHysteresis.LARGE,
            "output_level": True,
        },
    ),
    (
        "set_gpio_config",
        {
            "port": 3,
            "pin": 3,
            "mode": 12345,
            "input_hysteresis": DEVICE.GPIOInputHysteresis.LARGE,
            "output_level": True,
        },
    ),
    (
        "set_gpio_config",
        {
            "port": 3,
            "pin": 3,
            "mode": DEVICE.GPIOMode.OUTPUT_OPEN_DRAIN,
            "input_hysteresis": 12345,
            "output_level": True,
        },
    ),
    ("get_gpio_input", {"port": 5, "pin": 3}),
    ("get_gpio_input", {"port": 3, "pin": 256}),
    ("set_adc_channel_config", {"channel": 8, "enable": True}),
    ("get_adc_channel_config", {"channel": 8}),
    ("get_adc_channel_value", {"channel": 8}),
    ("set_adc_values_callback_configuration", {"period": Decimal("4294967.296"), "value_has_to_change": True}),
    (
        "set_count_callback_configuration",
        {"period": Decimal("4294967.296"), "value_has_to_change": True, "option": "o", "minimum": 3, "maximum": 3},
    ),
    (
        "set_count_callback_configuration",
        {"period": Decimal("0.003"), "value_has_to_change": True, "option": "?", "minimum": 3, "maximum": 3},
    ),
    (
        "set_count_callback_configuration",
        {"period": Decimal("0.003"), "value_has_to_change": True, "option": "o", "minimum": 4294967296, "maximum": 3},
    ),
    (
        "set_count_callback_configuration",
        {"period": Decimal("0.003"), "value_has_to_change": True, "option": "o", "minimum": 3, "maximum": 4294967296},
    ),
    ("get_value", {"sid": 2}),
    ("set_callback_configuration", {"sid": 2}),
    ("get_callback_configuration", {"sid": 2}),
]


def test_identity(device: BrickletXMC1400Breakout) -> None:
    """The device knows who it is."""
    assert device.DEVICE_IDENTIFIER.value == 279
    assert device.get_api_version() == (2, 0, 0)
    assert str(device).startswith("XMC1400 Breakout Bricklet with uid 12345")


def test_ids_match_the_official_bindings() -> None:
    """The ids of all functions and callbacks, that the official bindings know, are the same."""
    for name, value in OFFICIAL_FUNCTION_IDS.items():
        assert FunctionID.__members__[name].value == value, name
    for name, value in OFFICIAL_CALLBACK_IDS.items():
        name = name.removesuffix("_LOW_LEVEL") if name not in CallbackID.__members__ else name
        assert CallbackID.__members__[name].value == value, name


class TestRequests(DeviceTests):
    """The requests of the table `CALLS` and the invalid arguments of the table `REJECTED`."""


def test_callback_adc_values(device: BrickletXMC1400Breakout, connection: FakeConnection) -> None:
    """The callback ADC_VALUES is converted to an event."""
    connection.callback(CallbackID.ADC_VALUES, "8H", *([3] * 8,))
    assert summary(read_events(device)) == [(0, CallbackID.ADC_VALUES, (3,) * 8)]


def test_callback_count(device: BrickletXMC1400Breakout, connection: FakeConnection) -> None:
    """The callback COUNT is converted to an event."""
    connection.callback(CallbackID.COUNT, "I", *(3,))
    assert summary(read_events(device)) == [(1, CallbackID.COUNT, 3)]
