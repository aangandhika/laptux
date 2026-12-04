"""Huawei and HONOR plugin: MateBook and MagicBook laptops through the `huawei-wmi` driver (Linux 5.5+).

* Charge thresholds: `charge_control_start_threshold` and `charge_control_end_threshold` on the
  battery, standard attributes that the generic backends handle.
* Fn Lock: `/sys/devices/platform/huawei-wmi/fn_lock_state` (`backends.py`).

The driver binds to Huawei's WMI interface, which HONOR laptops share; DMI only names the laptop.
See docs/vendors/huawei.md.
"""

from __future__ import annotations

from ...core.manifest import BOOL, WriteRule
from ...core.plugins import Vendor
from .backends import PLATFORM, HuaweiFnLock
from .support import DEVICES, MODULES, checks, describe_device

VENDOR = Vendor(
    id="huawei",
    name="Huawei / HONOR",
    sys_vendors=("HUAWEI", "HONOR"),
    modules=("huawei_wmi",),
    min_kernel="5.5",
)

__all__ = ["BACKENDS", "CAPTURE", "DEVICES", "MODULES", "VENDOR", "WRITE_MANIFEST", "checks", "describe_device"]

BACKENDS: dict[str, list] = {
    "keyboard.fn_lock": [HuaweiFnLock],
}

WRITE_MANIFEST: tuple[WriteRule, ...] = (
    WriteRule("keyboard.fn_lock", (PLATFORM + "/fn_lock_state",), BOOL),
)

#: Extra files for `laptux report --capture`: the driver's platform device.
CAPTURE: tuple[str, ...] = (PLATFORM + "/fn_lock_state", PLATFORM + "/charge_control_thresholds")
