"""ASUS plugin: ROG, TUF, Zenbook and Vivobook laptops.

ASUS laptops have their own Linux daemons, asusd (asusctl) and supergfxd (supergfxctl). Laptux does not
compete with them (SPEC.md §16, §17):

* While they run, the charge limit, the power mode and the fan curves go through asusd and the GPU mode
  through supergfxd, over D-Bus (`backends.py`, `fancurves.py`, `dbus.py`), tried before the generic
  backends.
* Without them, the charge limit (`charge_control_end_threshold` of asus-wmi), the power modes
  (`platform_profile`) and the keyboard backlight use the generic backends, and the fan curves the
  `asus_custom_fan_curve` hwmon device of asus-wmi through the helper (`fancurves.py`).

See docs/vendors/asus.md.
"""

from __future__ import annotations

from ...core import curves
from ...core.manifest import CURVE, WriteRule
from ...core.model import END_THRESHOLD
from ...core.plugins import Vendor
from .backends import AsusdChargeLimit, AsusdPowerProfile, SupergfxdMode
from .fancurves import (
    FANS,
    HWMON,
    AsusdCpuFanCurve,
    AsusdGpuFanCurve,
    AsusdMidFanCurve,
    CpuFanCurve,
    GpuFanCurve,
    MidFanCurve,
)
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
    "fan.cpu_curve": [AsusdCpuFanCurve, CpuFanCurve],
    "fan.gpu_curve": [AsusdGpuFanCurve, GpuFanCurve],
    "fan.mid_curve": [AsusdMidFanCurve, MidFanCurve],
}


def _curve_rule(feature_id: str, role: str) -> WriteRule:
    number = FANS[role]
    return WriteRule(feature_id, (f"{HWMON}/pwm{number}_enable", f"{HWMON}/pwm{number}_auto_point[1-8]_temp",
                                  f"{HWMON}/pwm{number}_auto_point[1-8]_pwm"),
                     values=CURVE, low=curves.TEMPERATURE[0], high=curves.TEMPERATURE[1])


# The D-Bus backends run as the user and never write through the helper. Only the fan curves of asus-wmi
# (without asusd) do, one fan per rule.
WRITE_MANIFEST: tuple[WriteRule, ...] = (
    _curve_rule("fan.cpu_curve", "cpu"),
    _curve_rule("fan.gpu_curve", "gpu"),
    _curve_rule("fan.mid_curve", "mid"),
)
