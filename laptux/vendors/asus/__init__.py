"""ASUS plugin: ROG, TUF, Zenbook and Vivobook laptops.

ASUS laptops have their own Linux daemons, asusd (asusctl) and supergfxd (supergfxctl). Laptux does not
compete with them (SPEC.md §16, §17):

* While they run, the charge limit and the power mode go through asusd and the GPU mode through
  supergfxd, over D-Bus (`backends.py`, `dbus.py`), tried before the generic backends.
* Without them, the charge limit (`charge_control_end_threshold` of asus-wmi), the power modes
  (`platform_profile`) and the keyboard backlight use the generic backends.

See docs/vendors/asus.md.
"""

from __future__ import annotations

from ...core.manifest import WriteRule
from ...core.model import END_THRESHOLD
from ...core.plugins import Vendor
from .backends import AsusdChargeLimit, AsusdPowerProfile, SupergfxdMode
from .support import DEVICES, MODULES, checks, describe_device

VENDOR = Vendor(
    id="asus",
    name="ASUS",
    sys_vendors=("ASUSTeK COMPUTER INC.", "ASUS"),
    modules=("asus_wmi", "asus_nb_wmi", "asus_armoury"),
)

__all__ = ["BACKENDS", "DEVICES", "MODULES", "VENDOR", "WRITE_MANIFEST", "checks", "describe_device"]

BACKENDS: dict[str, list] = {
    END_THRESHOLD: [AsusdChargeLimit],
    "power.profile": [AsusdPowerProfile],
    "gpu.mode": [SupergfxdMode],
}

# The D-Bus backends run as the user and never write through the helper.
WRITE_MANIFEST: tuple[WriteRule, ...] = ()
