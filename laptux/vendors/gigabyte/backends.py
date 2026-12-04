"""Charge limit and fan mode of gigabyte-laptop-wmi (out of tree, github.com/tangalbert919/gigabyte-laptop-wmi).

The module's node is `/sys/devices/platform/aorus_laptop/` (module `aorus_laptop`, since September 2024)
or `/sys/devices/platform/gigabyte_laptop/` (older versions). Laptux uses three of its files:

* `charge_mode` (`0` normal, `1` custom) and `charge_limit` (60–100, used only in custom mode), as
  `battery.charge_end_threshold`: 100 is normal charging; a lower limit is written first and custom mode
  turned on after it. Versions before the rename read the raw register at load, so custom mode can read
  back as `4` (bit 2): any value other than `0` is custom.
* `fan_mode`: `0` normal, `1` silent, `2` gaming as `fan.mode`; `3` custom, `4` auto maximum and `5` fixed
  need a fan curve (roadmap PK-X06) or a fixed speed, so they are shown as states and never written.

The module reads these values from the embedded controller when it loads and remembers what was written
since. SPEC.md §9: attributes of an out-of-tree module are experimental, never restored at boot. Never
used: `debug_method` (arbitrary WMI calls), `fan_curve_*`, `fan_custom_speed`, `gpu_boost`.
"""

from __future__ import annotations

import os

from ...backends.generic.battery import ChargeEndThreshold
from ...core import sysfs
from ...core.features import CHOICE, EXPERIMENTAL, Choice, Feature
from ...core.i18n import N_, _

NODES = ("/sys/devices/platform/aorus_laptop", "/sys/devices/platform/gigabyte_laptop")
FULL = 100

FAN_MODES = {"0": "normal", "1": "silent", "2": "gaming", "3": "custom", "4": "auto-maximum", "5": "fixed"}
FAN_NUMBERS = {name: number for number, name in FAN_MODES.items()}
OFFERED = ("normal", "silent", "gaming")
FAN_TEXT = {
    "normal": (N_("Normal"), N_("The firmware's own fan speeds.")),
    "silent": (N_("Silent"), N_("Quieter fans; the laptop may run slower when it gets warm.")),
    "gaming": (N_("Gaming"), N_("Faster fans for long, heavy loads.")),
    "custom": (N_("Custom curve"), ""),
    "auto-maximum": (N_("Auto maximum"), ""),
    "fixed": (N_("Fixed speed"), ""),
}


def attr(name: str) -> str | None:
    """The file `name` at whichever node of the module exists."""
    for node in NODES:
        path = sysfs.path(f"{node}/{name}")
        if sysfs.exists(path):
            return path
    return None


class ChargeLimit(ChargeEndThreshold):
    tier = EXPERIMENTAL
    persist = False
    backend = "gigabyte-laptop-wmi: charge_mode, charge_limit"

    def available(self) -> bool:
        return sysfs.read_int(attr("charge_mode")) is not None and sysfs.read_int(attr("charge_limit")) is not None

    def bounds(self) -> tuple[int, int, int]:
        return (60, FULL, 1)

    def get(self):
        mode = sysfs.read_int(attr("charge_mode"))
        if mode == 0:
            return FULL  # normal charging
        limit = sysfs.read_int(attr("charge_limit"))
        return limit if mode is not None and limit is not None and 60 <= limit <= FULL else None

    def set(self, value) -> None:
        if int(value) >= FULL:
            sysfs.write(attr("charge_mode"), "0")
            return
        sysfs.write(attr("charge_limit"), str(int(value)))
        sysfs.write(attr("charge_mode"), "1")


class FanMode(Feature):
    id = "fan.mode"
    category = "device"
    kind = CHOICE
    tier = EXPERIMENTAL
    persist = False
    title = N_("Fan mode")
    subtitle = N_("Fan behaviour of the embedded controller, through gigabyte-laptop-wmi.")
    backend = "gigabyte-laptop-wmi: fan_mode"

    def available(self) -> bool:
        return sysfs.read(attr("fan_mode")) in FAN_MODES

    def get(self):
        return FAN_MODES.get(sysfs.read(attr("fan_mode")) or "")

    def choices(self) -> list[Choice]:
        return [Choice(mode, *FAN_TEXT[mode]) for mode in OFFERED]

    def describe_value(self, value) -> str:
        if value in FAN_TEXT and value not in OFFERED:
            return _(FAN_TEXT[value][0])  # set by another tool
        return super().describe_value(value)

    def aliases(self) -> dict[str, str]:
        return {"quiet": "silent", "default": "normal", "performance": "gaming"}

    def set(self, value) -> None:
        sysfs.write(attr("fan_mode"), FAN_NUMBERS[value])


def node_files(*names: str) -> tuple[str, ...]:
    return tuple(os.path.join(node, name) for node in NODES for name in names)
