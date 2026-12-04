"""Template for a new vendor plugin. Not loaded: names starting with `_` are skipped.

How to use it (CONTRIBUTING.md, "Adding a vendor", has the full guide):

1. Copy this directory to `laptux/vendors/<id>/`, where <id> is the brand in lower case (`acer`).
2. Fill in `VENDOR` below with the DMI `sys_vendor` values of the brand
   (`cat /sys/class/dmi/id/sys_vendor`). Matching is a case-insensitive prefix.
3. Write the backends in `backends.py`, list them in `BACKENDS`, and list every file they write in
   `WRITE_MANIFEST`. The helper refuses any write that no manifest rule allows (SPEC.md §10).
4. Adjust naming and diagnostics in `support.py` and the per-model data in `devices.toml`.
5. Add a fixture in `tests/fixtures/sysfs/<id>/`, tests, and `docs/vendors/<id>.md` (from
   `docs/vendors/_template.md`).

A plugin imports only from `laptux.core` and `laptux.backends.generic`, never from another vendor.
Use what the generic backends already offer (power_supply thresholds, platform_profile, LED
keyboard backlight, hwmon) and add only what is specific to the brand.
"""

from __future__ import annotations

from ...core.manifest import BOOL, WriteRule
from ...core.plugins import Vendor
from .backends import PLATFORM, ExampleFnLock
from .support import DEVICES, MODULES, checks, describe_device

VENDOR = Vendor(
    id="example",
    name="Example",
    sys_vendors=("Example Computer Co.",),
    modules=("example_laptop",),
    min_kernel=None,  # for example "6.10" when the driver attribute first appeared
)

__all__ = ["BACKENDS", "BIOS_SETTINGS", "DEVICES", "DISABLE", "LABELS", "MODULES", "VENDOR", "WRITE_MANIFEST", "checks",
           "describe_device"]

#: Feature ID (laptux/core/model.py) -> backend classes, tried before the generic ones.
BACKENDS: dict[str, list] = {
    "keyboard.fn_lock": [ExampleFnLock],
}

#: Every file the backends write, as glob patterns on the real /sys path, and the accepted values.
WRITE_MANIFEST: tuple[WriteRule, ...] = (
    WriteRule("keyboard.fn_lock", (PLATFORM + "/fn_lock",), BOOL),
)

#: The brand's own wording for generic features, for example:
#:     "battery.charge_mode": {"choices": {"conservation": (N_("Battery Saver"), N_("..."))}},
#:     "power.profile": {"subtitle": N_("Also switchable with Fn+F5.")},
LABELS: dict[str, dict] = {}

#: Feature IDs no laptop of this brand should offer, even when a generic backend finds them.
DISABLE: tuple[str, ...] = ()

#: Words and groups for the BIOS settings of a firmware-attributes device in the read-only viewer
#: (laptux/backends/generic/firmware_attributes.py), keyed by device and setting name, for example:
#:     "dell-wmi-sysman": {"PrimaryBattChargeCfg": {"values": {"PrimAcUse": N_("Primarily AC use")}},
#:                         "SomeSetting": {"group": "power"}},
#: Groups: security, boot, virtualization, network, devices, power, other.
BIOS_SETTINGS: dict[str, dict[str, dict]] = {}
