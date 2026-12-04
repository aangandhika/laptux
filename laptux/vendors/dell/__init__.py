"""Dell plugin: Alienware and Dell G laptops through the `alienware-wmi` driver (AWCC interface).

* Power modes (`platform_profile`, handler `alienware-wmi`), temperatures and fan speeds (hwmon
  `alienware_wmi`) use standard interfaces that the generic backends handle. On models with G-Mode the
  driver turns it on with the `performance` profile; `devices.toml` names that choice "G-Mode".
* Fan boost per fan role: `fan<N>_boost` of the `alienware_wmi` hwmon device (`backends.py`), as
  `fan.cpu_boost` and `fan.gpu_boost` in percent.
* Battery charging modes and thresholds of Dell laptops (`dell-laptop`) are generic as well.

The driver knows models by DMI product_name (`awcc_dmi_table`). See docs/vendors/dell.md.
"""

from __future__ import annotations

from ...core.manifest import INT, WriteRule
from ...core.plugins import Vendor
from .backends import BOOST, HWMON, CpuFanBoost, GpuFanBoost
from .support import DEVICES, MODULES, checks, describe_device

VENDOR = Vendor(
    id="dell",
    name="Dell",
    sys_vendors=("Dell Inc.", "Alienware"),
    modules=("alienware_wmi", "dell_laptop"),
)

__all__ = ["BACKENDS", "CAPTURE", "DEVICES", "MODULES", "VENDOR", "WRITE_MANIFEST", "checks", "describe_device"]

BACKENDS: dict[str, list] = {
    "fan.cpu_boost": [CpuFanBoost],
    "fan.gpu_boost": [GpuFanBoost],
}

# Only the boost files of the alienware_wmi hwmon device, in percent (the backend turns it into 0-255).
WRITE_MANIFEST: tuple[WriteRule, ...] = (
    WriteRule("fan.cpu_boost", (BOOST,), INT, 0, 100),
    WriteRule("fan.gpu_boost", (BOOST,), INT, 0, 100),
)

#: Extra files for `laptux report --capture`: the per-driver power mode handlers and the fans of the
#: alienware_wmi hwmon device where the backends look for them.
CAPTURE: tuple[str, ...] = (
    "/sys/class/platform-profile/platform-profile-*/name",
    "/sys/class/platform-profile/platform-profile-*/choices",
    "/sys/class/platform-profile/platform-profile-*/profile",
    HWMON + "/name",
    HWMON + "/fan[1-6]_label",
    HWMON + "/fan[1-6]_boost",
)
