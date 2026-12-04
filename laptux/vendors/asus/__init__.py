"""ASUS plugin: ROG, TUF, Zenbook and Vivobook laptops.

ASUS laptops have their own Linux daemons, asusd (asusctl) and supergfxd (supergfxctl). Laptux does not
compete with them (SPEC.md §16, §17): without them, the charge limit (`charge_control_end_threshold` of
asus-wmi), the power modes (`platform_profile`) and the keyboard backlight use the generic backends.

See docs/vendors/asus.md.
"""

from __future__ import annotations

from ...core.manifest import WriteRule
from ...core.plugins import Vendor
from .support import DEVICES, MODULES, checks, describe_device

VENDOR = Vendor(
    id="asus",
    name="ASUS",
    sys_vendors=("ASUSTeK COMPUTER INC.", "ASUS"),
    modules=("asus_wmi", "asus_nb_wmi", "asus_armoury"),
)

__all__ = ["BACKENDS", "DEVICES", "MODULES", "VENDOR", "WRITE_MANIFEST", "checks", "describe_device"]

BACKENDS: dict[str, list] = {}

WRITE_MANIFEST: tuple[WriteRule, ...] = ()
