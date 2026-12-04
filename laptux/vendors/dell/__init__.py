"""Dell plugin: Alienware and Dell G laptops through the `alienware-wmi` driver (AWCC interface).

* Power modes (`platform_profile`, handler `alienware-wmi`), temperatures and fan speeds (hwmon
  `alienware_wmi`) use standard interfaces that the generic backends handle. On models with G-Mode the
  driver turns it on with the `performance` profile; `devices.toml` names that choice "G-Mode".
* Battery charging modes and thresholds of other Dell laptops (`dell-laptop`) are generic as well.

The driver knows models by DMI product_name (`awcc_dmi_table`). See docs/vendors/dell.md.
"""

from __future__ import annotations

from ...core.manifest import WriteRule
from ...core.plugins import Vendor
from .support import DEVICES, MODULES, checks, describe_device

VENDOR = Vendor(
    id="dell",
    name="Dell",
    sys_vendors=("Dell Inc.", "Alienware"),
    modules=("alienware_wmi", "dell_laptop"),
)

__all__ = ["BACKENDS", "CAPTURE", "DEVICES", "MODULES", "VENDOR", "WRITE_MANIFEST", "checks", "describe_device"]

BACKENDS: dict[str, list] = {}

WRITE_MANIFEST: tuple[WriteRule, ...] = ()

#: Extra files for `laptux report --capture`: the per-driver power mode handlers.
CAPTURE: tuple[str, ...] = (
    "/sys/class/platform-profile/platform-profile-*/name",
    "/sys/class/platform-profile/platform-profile-*/choices",
    "/sys/class/platform-profile/platform-profile-*/profile",
)
