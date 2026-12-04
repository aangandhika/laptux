"""Acer plugin: Predator and Nitro laptops through `acer-wmi`, and the battery health mode of `acer-wmi-battery`.

* Power modes (`platform_profile`, handler `acer-wmi`), temperatures and fan speeds (hwmon `acer`) and
  the battery health mode (`charge_types` Standard/Long_Life, Linux 7.4) use standard interfaces that
  the generic backends handle. `devices.toml` gives the power modes Acer's names on Predator and Nitro
  (Eco, Quiet, Balanced, Performance, Turbo); `LABELS` names the health mode by what it does.
* Maximum fan speed: `pwm1_enable`/`pwm2_enable` of the `acer` hwmon device (`backends.py`, Linux 6.19+).
* Linuwu-Sense, the out-of-tree replacement for acer-wmi (`linuwu.py`): its battery limiter and fan
  speed, experimental.

The driver picks models by DMI product_name (`acer_quirks`). See docs/vendors/acer.md.
"""

from __future__ import annotations

from ...core.i18n import N_
from ...core.manifest import BOOL, ENUM, WriteRule
from ...core.plugins import Vendor
from .backends import HWMON, TurboFans
from .linuwu import FAN_SPEED, LIMITER, BatteryLimiter, FanSpeed
from .support import DEVICES, MODULES, checks, describe_device

VENDOR = Vendor(
    id="acer",
    name="Acer",
    sys_vendors=("Acer",),
    modules=("acer_wmi", "acer_wmi_battery", "linuwu_sense"),
)

__all__ = ["BACKENDS", "CAPTURE", "DEVICES", "LABELS", "MODULES", "VENDOR", "WRITE_MANIFEST", "checks",
           "describe_device"]

BACKENDS: dict[str, list] = {
    "battery.charge_mode": [BatteryLimiter],
    "fan.boost": [TurboFans, FanSpeed],
}

# Only the fan modes of the acer hwmon device under the acer-wmi platform device, and the two
# Linuwu-Sense files Laptux uses.
WRITE_MANIFEST: tuple[WriteRule, ...] = (
    WriteRule("fan.boost", (HWMON + "/pwm[12]_enable", *FAN_SPEED), BOOL),
    WriteRule("battery.charge_mode", LIMITER, ENUM),
)

#: Acer's battery health mode is the Long_Life charge type of acer-wmi-battery: it stops at 80%.
LABELS: dict[str, dict] = {
    "battery.charge_mode": {
        "choices": {
            "conservation": (N_("Limit to 80%"),
                             N_("Acer's battery health mode: stops charging at 80% to make the battery last longer. "
                                "Best if you keep the charger connected all day.")),
        },
    },
}

#: Extra files for `laptux report --capture`: the per-driver power mode handlers, and what the fan
#: backend reads where it reads it.
CAPTURE: tuple[str, ...] = (
    "/sys/class/platform-profile/platform-profile-*/name",
    "/sys/class/platform-profile/platform-profile-*/choices",
    "/sys/class/platform-profile/platform-profile-*/profile",
    HWMON + "/name",
    HWMON + "/pwm[12]_enable",
    *LIMITER,
    *FAN_SPEED,
)
