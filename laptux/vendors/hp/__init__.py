"""HP plugin: OMEN and Victus laptops through the `hp-wmi` driver.

* Power modes (`platform_profile`, handler `hp-wmi`) and fan speeds (hwmon `hp`) use standard
  interfaces that the generic backends handle.
* Maximum fan speed: `pwm1_enable` of the `hp` hwmon device (`backends.py`), experimental.

The driver tells models apart by DMI `board_name` (such as `8A26`). See docs/vendors/hp.md.
"""

from __future__ import annotations

from ...core.manifest import BOOL, WriteRule
from ...core.plugins import Vendor
from .backends import HWMON, MaxFanSpeed
from .support import DEVICES, MODULES, checks, describe_device

VENDOR = Vendor(
    id="hp",
    name="HP",
    sys_vendors=("HP", "Hewlett-Packard"),
    modules=("hp_wmi",),
)

__all__ = ["BACKENDS", "CAPTURE", "DEVICES", "MODULES", "VENDOR", "WRITE_MANIFEST", "checks", "describe_device"]

BACKENDS: dict[str, list] = {
    "fan.boost": [MaxFanSpeed],
}

# Only the hp-wmi hwmon device: the fans of no other chip can be written.
WRITE_MANIFEST: tuple[WriteRule, ...] = (
    WriteRule("fan.boost", (HWMON + "/pwm1_enable",), BOOL),
)

#: Extra files for `laptux report --capture`: what the backend reads, where it reads it.
CAPTURE: tuple[str, ...] = (HWMON + "/name", HWMON + "/pwm1_enable")
