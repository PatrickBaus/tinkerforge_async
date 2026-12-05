"""Tests for the human-readable names of the Bricks and Bricklets."""

import pytest

from .device_tests import RegisteredDevice, registered_devices

DEVICES = sorted(registered_devices(), key=lambda cls: cls.__name__)


@pytest.mark.parametrize("device_class", DEVICES, ids=[cls.__name__ for cls in DEVICES])
def test_every_device_has_a_display_name(device_class: RegisteredDevice) -> None:
    """Every registered device names its type, e.g. "Humidity Bricklet 2.0"."""
    name = device_class.DEVICE_DISPLAY_NAME
    assert isinstance(name, str) and name and name.strip() == name


def test_the_display_names_are_unique() -> None:
    """The display name tells the types apart."""
    names = [device_class.DEVICE_DISPLAY_NAME for device_class in DEVICES]
    assert len(names) == len(set(names))
