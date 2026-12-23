"""Tests for the Distance IR Bricklet. Generated from the Tinkerforge API definitions."""

# pylint: disable=duplicate-code,too-many-lines,line-too-long,unused-import

from decimal import Decimal
from typing import Any

from tinkerforge_async.bricklet_distance_ir import BrickletDistanceIR
from tinkerforge_async.devices import AdvancedCallbackConfiguration, BasicCallbackConfiguration
from tinkerforge_async.devices import ThresholdOption as Threshold

from .device_tests import DeviceTests
from .fake_connection import Arguments, Call, FakeConnection, chunk, read_events, request, run, summary

DEVICE = BrickletDistanceIR
FunctionID = BrickletDistanceIR.FunctionID
CallbackID = BrickletDistanceIR.CallbackID

# The function and callback ids of the official Tinkerforge Python bindings 2.1.32
OFFICIAL_FUNCTION_IDS: dict[str, int] = {
    "GET_DISTANCE": 1,
    "GET_ANALOG_VALUE": 2,
    "SET_SAMPLING_POINT": 3,
    "GET_SAMPLING_POINT": 4,
    "SET_DISTANCE_CALLBACK_PERIOD": 5,
    "GET_DISTANCE_CALLBACK_PERIOD": 6,
    "SET_ANALOG_VALUE_CALLBACK_PERIOD": 7,
    "GET_ANALOG_VALUE_CALLBACK_PERIOD": 8,
    "SET_DISTANCE_CALLBACK_THRESHOLD": 9,
    "GET_DISTANCE_CALLBACK_THRESHOLD": 10,
    "SET_ANALOG_VALUE_CALLBACK_THRESHOLD": 11,
    "GET_ANALOG_VALUE_CALLBACK_THRESHOLD": 12,
    "SET_DEBOUNCE_PERIOD": 13,
    "GET_DEBOUNCE_PERIOD": 14,
}
OFFICIAL_CALLBACK_IDS: dict[str, int] = {
    "DISTANCE": 15,
    "ANALOG_VALUE": 16,
    "DISTANCE_REACHED": 17,
    "ANALOG_VALUE_REACHED": 18,
}

CALLS: list[Call] = [
    Call("get_distance", FunctionID.GET_DISTANCE, (), reply=("H", (3,)), result=Decimal("0.003")),
    Call("get_analog_value", FunctionID.GET_ANALOG_VALUE, (), reply=("H", (3,)), result=3),
    Call(
        "set_sampling_point",
        FunctionID.SET_SAMPLING_POINT,
        {"position": 3, "distance": Decimal("0.0003")},
        sent=("B H", (3, 3)),
    ),
    Call(
        "set_sampling_point",
        FunctionID.SET_SAMPLING_POINT,
        {"position": 3, "distance": Decimal("0.0003"), "response_expected": False},
        sent=("B H", (3, 3)),
        response_expected=False,
    ),
    Call(
        "get_sampling_point",
        FunctionID.GET_SAMPLING_POINT,
        {"position": 3},
        sent=("B", (3,)),
        reply=("H", (3,)),
        result=Decimal("0.0003"),
    ),
    Call(
        "set_distance_callback_period",
        FunctionID.SET_DISTANCE_CALLBACK_PERIOD,
        {"period": Decimal("0.003")},
        sent=("I", (3,)),
    ),
    Call(
        "set_distance_callback_period",
        FunctionID.SET_DISTANCE_CALLBACK_PERIOD,
        {"period": Decimal("0.003"), "response_expected": False},
        sent=("I", (3,)),
        response_expected=False,
    ),
    Call(
        "get_distance_callback_period",
        FunctionID.GET_DISTANCE_CALLBACK_PERIOD,
        (),
        reply=("I", (3,)),
        result=Decimal("0.003"),
    ),
    Call(
        "set_analog_value_callback_period",
        FunctionID.SET_ANALOG_VALUE_CALLBACK_PERIOD,
        {"period": Decimal("0.003")},
        sent=("I", (3,)),
    ),
    Call(
        "set_analog_value_callback_period",
        FunctionID.SET_ANALOG_VALUE_CALLBACK_PERIOD,
        {"period": Decimal("0.003"), "response_expected": False},
        sent=("I", (3,)),
        response_expected=False,
    ),
    Call(
        "get_analog_value_callback_period",
        FunctionID.GET_ANALOG_VALUE_CALLBACK_PERIOD,
        (),
        reply=("I", (3,)),
        result=Decimal("0.003"),
    ),
    Call(
        "set_distance_callback_threshold",
        FunctionID.SET_DISTANCE_CALLBACK_THRESHOLD,
        {"option": "o", "minimum": Decimal("0.003"), "maximum": Decimal("0.003")},
        sent=("c H H", ("o", 3, 3)),
    ),
    Call(
        "set_distance_callback_threshold",
        FunctionID.SET_DISTANCE_CALLBACK_THRESHOLD,
        {"option": "o", "minimum": Decimal("0.003"), "maximum": Decimal("0.003"), "response_expected": False},
        sent=("c H H", ("o", 3, 3)),
        response_expected=False,
    ),
    Call(
        "get_distance_callback_threshold",
        FunctionID.GET_DISTANCE_CALLBACK_THRESHOLD,
        (),
        reply=("c H H", ("o", 4, 5)),
        result=BasicCallbackConfiguration(Threshold.OUTSIDE, Decimal("0.004"), Decimal("0.005")),
    ),
    Call(
        "set_analog_value_callback_threshold",
        FunctionID.SET_ANALOG_VALUE_CALLBACK_THRESHOLD,
        {"option": "o", "minimum": 3, "maximum": 3},
        sent=("c H H", ("o", 3, 3)),
    ),
    Call(
        "set_analog_value_callback_threshold",
        FunctionID.SET_ANALOG_VALUE_CALLBACK_THRESHOLD,
        {"option": "o", "minimum": 3, "maximum": 3, "response_expected": False},
        sent=("c H H", ("o", 3, 3)),
        response_expected=False,
    ),
    Call(
        "get_analog_value_callback_threshold",
        FunctionID.GET_ANALOG_VALUE_CALLBACK_THRESHOLD,
        (),
        reply=("c H H", ("o", 4, 5)),
        result=BasicCallbackConfiguration(Threshold.OUTSIDE, Decimal("4"), Decimal("5")),
    ),
    Call(
        "set_debounce_period", FunctionID.SET_DEBOUNCE_PERIOD, {"debounce_period": Decimal("0.003")}, sent=("I", (3,))
    ),
    Call(
        "set_debounce_period",
        FunctionID.SET_DEBOUNCE_PERIOD,
        {"debounce_period": Decimal("0.003"), "response_expected": False},
        sent=("I", (3,)),
        response_expected=False,
    ),
    Call("get_debounce_period", FunctionID.GET_DEBOUNCE_PERIOD, (), reply=("I", (3,)), result=Decimal("0.003")),
    Call("get_value", FunctionID.GET_DISTANCE, {"sid": 0}, reply=("H", (3,)), result=Decimal("0.003")),
    Call("get_value", FunctionID.GET_ANALOG_VALUE, {"sid": 1}, reply=("H", (3,)), result=3),
]

REJECTED: list[tuple[str, Arguments]] = [
    ("set_sampling_point", {"position": 128, "distance": Decimal("0.0003")}),
    ("set_sampling_point", {"position": 3, "distance": Decimal("6.5536")}),
    ("get_sampling_point", {"position": 128}),
    ("set_distance_callback_period", {"period": Decimal("4294967.296")}),
    ("set_analog_value_callback_period", {"period": Decimal("4294967.296")}),
    ("set_distance_callback_threshold", {"option": "?", "minimum": Decimal("0.003"), "maximum": Decimal("0.003")}),
    ("set_distance_callback_threshold", {"option": "o", "minimum": Decimal("65.536"), "maximum": Decimal("0.003")}),
    ("set_distance_callback_threshold", {"option": "o", "minimum": Decimal("0.003"), "maximum": Decimal("65.536")}),
    ("set_analog_value_callback_threshold", {"option": "?", "minimum": 3, "maximum": 3}),
    ("set_analog_value_callback_threshold", {"option": "o", "minimum": 65536, "maximum": 3}),
    ("set_analog_value_callback_threshold", {"option": "o", "minimum": 3, "maximum": 65536}),
    ("set_debounce_period", {"debounce_period": Decimal("4294967.296")}),
    ("get_value", {"sid": 2}),
    ("set_callback_configuration", {"sid": 2}),
    ("get_callback_configuration", {"sid": 2}),
]


def test_identity(device: BrickletDistanceIR) -> None:
    """The device knows who it is."""
    assert device.DEVICE_IDENTIFIER.value == 25
    assert device.get_api_version() == (2, 0, 1)
    assert str(device).startswith("Distance IR Bricklet with uid 12345")


def test_ids_match_the_official_bindings() -> None:
    """The ids of all functions and callbacks, that the official bindings know, are the same."""
    for name, value in OFFICIAL_FUNCTION_IDS.items():
        assert FunctionID.__members__[name].value == value, name
    for name, value in OFFICIAL_CALLBACK_IDS.items():
        name = name.removesuffix("_LOW_LEVEL") if name not in CallbackID.__members__ else name
        assert CallbackID.__members__[name].value == value, name


class TestRequests(DeviceTests):
    """The requests of the table `CALLS` and the invalid arguments of the table `REJECTED`."""


def test_callback_configuration_of_sid_0(device: BrickletDistanceIR, connection: FakeConnection) -> None:
    """The period and the threshold are configured by separate functions."""
    run(
        device.set_callback_configuration(
            sid=0,
            period=1,
            value_has_to_change=True,
            option=Threshold.OUTSIDE,
            minimum=Decimal("0.003"),
            maximum=Decimal("0.004"),
        )
    )
    assert sorted(connection.requests, key=lambda request: request.function_id.value) == sorted(
        [
            request(FunctionID.SET_DISTANCE_CALLBACK_PERIOD, "I", *(1000,)),
            request(FunctionID.SET_DISTANCE_CALLBACK_THRESHOLD, "c H H", *("o", 3, 4)),
        ],
        key=lambda request: request.function_id.value,
    )
    connection.requests.clear()
    connection.reply(FunctionID.GET_DISTANCE_CALLBACK_PERIOD, "I", 1000)
    connection.reply(FunctionID.GET_DISTANCE_CALLBACK_THRESHOLD, "c H H", "o", 3, 4)
    assert run(device.get_callback_configuration(sid=0)) == AdvancedCallbackConfiguration(
        Decimal(1), True, Threshold.OUTSIDE, Decimal("0.003"), Decimal("0.004")
    )


def test_callback_configuration_of_sid_1(device: BrickletDistanceIR, connection: FakeConnection) -> None:
    """The period and the threshold are configured by separate functions."""
    run(
        device.set_callback_configuration(
            sid=1, period=1, value_has_to_change=True, option=Threshold.OUTSIDE, minimum=3, maximum=4
        )
    )
    assert sorted(connection.requests, key=lambda request: request.function_id.value) == sorted(
        [
            request(FunctionID.SET_ANALOG_VALUE_CALLBACK_PERIOD, "I", *(1000,)),
            request(FunctionID.SET_ANALOG_VALUE_CALLBACK_THRESHOLD, "c H H", *("o", 3, 4)),
        ],
        key=lambda request: request.function_id.value,
    )
    connection.requests.clear()
    connection.reply(FunctionID.GET_ANALOG_VALUE_CALLBACK_PERIOD, "I", 1000)
    connection.reply(FunctionID.GET_ANALOG_VALUE_CALLBACK_THRESHOLD, "c H H", "o", 3, 4)
    assert run(device.get_callback_configuration(sid=1)) == AdvancedCallbackConfiguration(
        Decimal(1), True, Threshold.OUTSIDE, Decimal("3"), Decimal("4")
    )


def test_callback_distance(device: BrickletDistanceIR, connection: FakeConnection) -> None:
    """The callback DISTANCE is converted to an event."""
    connection.callback(CallbackID.DISTANCE, "H", *(3,))
    assert summary(read_events(device)) == [(0, CallbackID.DISTANCE, Decimal("0.003"))]


def test_callback_analog_value(device: BrickletDistanceIR, connection: FakeConnection) -> None:
    """The callback ANALOG_VALUE is converted to an event."""
    connection.callback(CallbackID.ANALOG_VALUE, "H", *(3,))
    assert summary(read_events(device)) == [(1, CallbackID.ANALOG_VALUE, 3)]


def test_callback_distance_reached(device: BrickletDistanceIR, connection: FakeConnection) -> None:
    """The callback DISTANCE_REACHED is converted to an event."""
    connection.callback(CallbackID.DISTANCE_REACHED, "H", *(3,))
    assert summary(read_events(device)) == [(0, CallbackID.DISTANCE_REACHED, Decimal("0.003"))]


def test_callback_analog_value_reached(device: BrickletDistanceIR, connection: FakeConnection) -> None:
    """The callback ANALOG_VALUE_REACHED is converted to an event."""
    connection.callback(CallbackID.ANALOG_VALUE_REACHED, "H", *(3,))
    assert summary(read_events(device)) == [(1, CallbackID.ANALOG_VALUE_REACHED, 3)]
