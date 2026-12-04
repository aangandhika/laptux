"""Firmware attributes: BIOS settings in `/sys/class/firmware-attributes/<device>/attributes/<name>/`.

A standard kernel class (Documentation/ABI/testing/sysfs-class-firmware-attributes) through which
drivers such as samsung-galaxybook, think-lmi, dell-wmi-sysman and hp-bioscfg expose firmware
settings. Each attribute is a directory with `type`, `current_value` and, for enumerations,
`possible_values` (separated by `;`).

Which attribute means which setting depends on the driver, so vendor plugins subclass the backends
here and name the device and the attribute. Firmware keeps these values itself, so they are never
re-applied at boot.
"""

from __future__ import annotations

import os

from ...core import sysfs
from ...core.features import TOGGLE, Feature

FIRMWARE_ATTRIBUTES = "/sys/class/firmware-attributes"


def attribute_path(device: str, name: str, field: str = "current_value") -> str:
    """The path of one field as the kernel documents it (for write manifests)."""
    return f"{FIRMWARE_ATTRIBUTES}/{device}/attributes/{name}/{field}"


def attribute_dir(device: str, name: str) -> str | None:
    candidate = sysfs.path(f"{FIRMWARE_ATTRIBUTES}/{device}/attributes/{name}")
    return candidate if os.path.isdir(candidate) else None


class FirmwareAttributeToggle(Feature):
    """An `enumeration` attribute whose possible values are exactly 0 and 1."""

    kind = TOGGLE
    privileged = True
    persist = False  # the firmware keeps it
    DEVICE = ""
    NAME = ""

    def _field(self, field: str) -> str | None:
        directory = attribute_dir(self.DEVICE, self.NAME)
        return os.path.join(directory, field) if directory else None

    def available(self) -> bool:
        if sysfs.read(self._field("type")) != "enumeration":
            return False
        values = (sysfs.read(self._field("possible_values"), "") or "").split(";")
        return sorted(v.strip() for v in values if v.strip()) == ["0", "1"] and self.get() is not None

    def get(self):
        value = sysfs.read(self._field("current_value"))
        return None if value not in ("0", "1") else value == "1"

    def set(self, value) -> None:
        sysfs.write(self._field("current_value"), "1" if value else "0")
