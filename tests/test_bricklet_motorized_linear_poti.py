"""Tests for the Motorized Linear Poti Bricklet. Generated from the Tinkerforge API definitions."""

# pylint: disable=duplicate-code,too-many-lines,line-too-long,unused-import

from decimal import Decimal
from typing import Any

from tinkerforge_async.bricklet_motorized_linear_poti import BrickletMotorizedLinearPoti, GetMotorPosition
from tinkerforge_async.devices import AdvancedCallbackConfiguration
from tinkerforge_async.devices import ThresholdOption as Threshold

from .device_tests import DeviceTests
from .fake_connection import Arguments, Call, FakeConnection, chunk, read_events, request, run, summary

DEVICE = BrickletMotorizedLinearPoti
FunctionID = BrickletMotorizedLinearPoti.FunctionID
CallbackID = BrickletMotorizedLinearPoti.CallbackID

# The function and callback ids of the official Tinkerforge Python bindings 2.1.32
OFFICIAL_FUNCTION_IDS: dict[str, int] = {
    "GET_POSITION": 1,
    "SET_POSITION_CALLBACK_CONFIGURATION": 2,
    "GET_POSITION_CALLBACK_CONFIGURATION": 3,
    "SET_MOTOR_POSITION": 5,
    "GET_MOTOR_POSITION": 6,
    "CALIBRATE": 7,
    "SET_POSITION_REACHED_CALLBACK_CONFIGURATION": 8,
    "GET_POSITION_REACHED_CALLBACK_CONFIGURATION": 9,
}
OFFICIAL_CALLBACK_IDS: dict[str, int] = {"POSITION": 4, "POSITION_REACHED": 10}

CALLS: list[Call] = [
    Call("get_position", FunctionID.GET_POSITION, (), reply=("H", (3,)), result=3),
    Call(
        "set_position_callback_configuration",
        FunctionID.SET_POSITION_CALLBACK_CONFIGURATION,
        {"period": Decimal("0.003"), "value_has_to_change": True, "option": "o", "minimum": 3, "maximum": 3},
        sent=("I ! c H H", (3, True, "o", 3, 3)),
    ),
    Call(
        "set_position_callback_configuration",
        FunctionID.SET_POSITION_CALLBACK_CONFIGURATION,
        {
            "period": Decimal("0.003"),
            "value_has_to_change": True,
            "option": "o",
            "minimum": 3,
            "maximum": 3,
            "response_expected": False,
        },
        sent=("I ! c H H", (3, True, "o", 3, 3)),
        response_expected=False,
    ),
    Call(
        "get_position_callback_configuration",
        FunctionID.GET_POSITION_CALLBACK_CONFIGURATION,
        (),
        reply=("I ! c H H", (3, True, "o", 6, 7)),
        result=AdvancedCallbackConfiguration(Decimal("0.003"), True, Threshold.OUTSIDE, Decimal("6"), Decimal("7")),
    ),
    Call(
        "set_motor_position",
        FunctionID.SET_MOTOR_POSITION,
        {"position": 3, "drive_mode": DEVICE.DriveMode.SMOOTH, "hold_position": True},
        sent=("H B !", (3, 1, True)),
    ),
    Call(
        "set_motor_position",
        FunctionID.SET_MOTOR_POSITION,
        {"position": 3, "drive_mode": DEVICE.DriveMode.SMOOTH, "hold_position": True, "response_expected": False},
        sent=("H B !", (3, 1, True)),
        response_expected=False,
    ),
    Call(
        "get_motor_position",
        FunctionID.GET_MOTOR_POSITION,
        (),
        reply=("H B ! !", (3, 1, True, True)),
        result=GetMotorPosition(3, DEVICE.DriveMode.SMOOTH, True, True),
    ),
    Call("calibrate", FunctionID.CALIBRATE, ()),
    Call("calibrate", FunctionID.CALIBRATE, (False,), response_expected=False),
    Call(
        "set_position_reached_callback_configuration",
        FunctionID.SET_POSITION_REACHED_CALLBACK_CONFIGURATION,
        {"enabled": True},
        sent=("!", (True,)),
    ),
    Call(
        "set_position_reached_callback_configuration",
        FunctionID.SET_POSITION_REACHED_CALLBACK_CONFIGURATION,
        {"enabled": True, "response_expected": False},
        sent=("!", (True,)),
        response_expected=False,
    ),
    Call(
        "get_position_reached_callback_configuration",
        FunctionID.GET_POSITION_REACHED_CALLBACK_CONFIGURATION,
        (),
        reply=("!", (True,)),
        result=True,
    ),
    Call("get_value", FunctionID.GET_POSITION, {"sid": 0}, reply=("H", (3,)), result=3),
    Call(
        "set_callback_configuration",
        FunctionID.SET_POSITION_CALLBACK_CONFIGURATION,
        {"sid": 0, "period": 1, "value_has_to_change": True, "option": Threshold.OUTSIDE, "minimum": 3, "maximum": 4},
        sent=("I ! c H H", (1000, True, "o", 3, 4)),
    ),
    Call(
        "get_callback_configuration",
        FunctionID.GET_POSITION_CALLBACK_CONFIGURATION,
        {"sid": 0},
        reply=("I ! c H H", (1000, True, "o", 3, 4)),
        result=AdvancedCallbackConfiguration(Decimal(1), True, Threshold.OUTSIDE, Decimal("3"), Decimal("4")),
    ),
]

REJECTED: list[tuple[str, Arguments]] = [
    (
        "set_position_callback_configuration",
        {"period": Decimal("4294967.296"), "value_has_to_change": True, "option": "o", "minimum": 3, "maximum": 3},
    ),
    (
        "set_position_callback_configuration",
        {"period": Decimal("0.003"), "value_has_to_change": True, "option": "?", "minimum": 3, "maximum": 3},
    ),
    (
        "set_position_callback_configuration",
        {"period": Decimal("0.003"), "value_has_to_change": True, "option": "o", "minimum": 65536, "maximum": 3},
    ),
    (
        "set_position_callback_configuration",
        {"period": Decimal("0.003"), "value_has_to_change": True, "option": "o", "minimum": 3, "maximum": 65536},
    ),
    ("set_motor_position", {"position": 101, "drive_mode": DEVICE.DriveMode.SMOOTH, "hold_position": True}),
    ("set_motor_position", {"position": 3, "drive_mode": 12345, "hold_position": True}),
    ("get_value", {"sid": 2}),
    ("set_callback_configuration", {"sid": 2}),
    ("get_callback_configuration", {"sid": 2}),
]


def test_identity(device: BrickletMotorizedLinearPoti) -> None:
    """The device knows who it is."""
    assert device.DEVICE_IDENTIFIER.value == 267
    assert device.get_api_version() == (2, 0, 0)
    assert str(device).startswith("Motorized Linear Poti Bricklet with uid 12345")


def test_ids_match_the_official_bindings() -> None:
    """The ids of all functions and callbacks, that the official bindings know, are the same."""
    for name, value in OFFICIAL_FUNCTION_IDS.items():
        assert FunctionID.__members__[name].value == value, name
    for name, value in OFFICIAL_CALLBACK_IDS.items():
        name = name.removesuffix("_LOW_LEVEL") if name not in CallbackID.__members__ else name
        assert CallbackID.__members__[name].value == value, name


class TestRequests(DeviceTests):
    """The requests of the table `CALLS` and the invalid arguments of the table `REJECTED`."""


def test_callback_position(device: BrickletMotorizedLinearPoti, connection: FakeConnection) -> None:
    """The callback POSITION is converted to an event."""
    connection.callback(CallbackID.POSITION, "H", *(3,))
    assert summary(read_events(device)) == [(0, CallbackID.POSITION, 3)]


def test_callback_position_reached(device: BrickletMotorizedLinearPoti, connection: FakeConnection) -> None:
    """The callback POSITION_REACHED is converted to an event."""
    connection.callback(CallbackID.POSITION_REACHED, "H", *(3,))
    assert summary(read_events(device)) == [(1, CallbackID.POSITION_REACHED, 3)]
