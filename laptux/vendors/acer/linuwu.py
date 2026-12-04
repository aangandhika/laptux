"""Linuwu-Sense: an out-of-tree replacement for acer-wmi (github.com/0x7375646F/Linuwu-Sense). Experimental.

The module blacklists acer-wmi and takes over its platform device. Power modes (`platform_profile`) and
the `acer` hwmon device stay standard, without fan control. Its own attributes live in a group under
the device: `/sys/devices/platform/acer-wmi/predator_sense/` or `.../nitro_sense/` (the README reaches
them through `/sys/module/linuwu_sense/drivers/platform:acer-wmi/acer-wmi/`). Laptux uses two of them:

* `battery_limiter`: `1` stops charging at 80% (read back from the firmware), as `battery.charge_mode`.
  It steps aside when the standard `charge_types` of acer-wmi-battery exists (Linux 7.4).
* `fan_speed`: `CPU,GPU` in percent, `0` automatic, read back from the module's own memory. Laptux writes
  `100,100` or `0,0` as `fan.boost`; other values (custom speeds) are an unknown state.

The others have no Laptux setting (LCD overdrive, boot sound, keyboard timeout, RGB), would be a
different setting (USB charging levels) or run a full discharge (calibration). SPEC.md §9: attributes of
an out-of-tree module are experimental, and experimental features are never restored at boot.
"""

from __future__ import annotations

import os

from ...backends.generic.battery import ChargeModeBase, ChargeTypes, charge_mode_choice
from ...core import sysfs
from ...core.features import EXPERIMENTAL, TOGGLE, Choice, Feature
from ...core.i18n import N_

MODULE = "/sys/module/linuwu_sense"
DEVICE = "/sys/devices/platform/acer-wmi"
GROUPS = ("predator_sense", "nitro_sense")
LIMITER = tuple(f"{DEVICE}/{group}/battery_limiter" for group in GROUPS)
FAN_SPEED = tuple(f"{DEVICE}/{group}/fan_speed" for group in GROUPS)
FULL, AUTOMATIC = "100,100", "0,0"


def attribute(candidates: tuple[str, ...]) -> str | None:
    """The first of these Linuwu-Sense files that exists, only while the module is loaded."""
    if not os.path.isdir(sysfs.path(MODULE)):
        return None
    return next((path for path in map(sysfs.path, candidates) if sysfs.exists(path)), None)


class BatteryLimiter(ChargeModeBase):
    tier = EXPERIMENTAL
    persist = False
    backend = "Linuwu-Sense: battery_limiter"

    def available(self) -> bool:
        if ChargeTypes().available():
            return False  # the standard interface of acer-wmi-battery wins
        return sysfs.read(attribute(LIMITER)) in ("0", "1")

    def get(self):
        value = sysfs.read(attribute(LIMITER))
        return {"0": "standard", "1": "conservation"}.get(value or "")

    def choices(self) -> list[Choice]:
        return [charge_mode_choice("standard"), charge_mode_choice("conservation")]

    def set(self, value) -> None:
        sysfs.write(attribute(LIMITER), "1" if value == "conservation" else "0")


class FanSpeed(Feature):
    id = "fan.boost"
    category = "device"
    kind = TOGGLE
    tier = EXPERIMENTAL
    persist = False
    title = N_("Maximum fan speed")
    subtitle = N_("Runs the fans at full speed. Loud. Turn it off to give control back to the firmware.")
    backend = "Linuwu-Sense: fan_speed"

    def available(self) -> bool:
        value = sysfs.read(attribute(FAN_SPEED)) or ""
        return value.replace(",", "").isdigit() and value.count(",") == 1

    def get(self):
        value = (sysfs.read(attribute(FAN_SPEED)) or "").replace(" ", "")
        return {FULL: True, AUTOMATIC: False}.get(value)  # custom speeds: set by another tool

    def set(self, value) -> None:
        sysfs.write(attribute(FAN_SPEED), FULL if value else AUTOMATIC)
