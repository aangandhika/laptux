"""ASUS fan curves: written once, run by the firmware (SPEC.md §16, stage 1; roadmap package PK-X04).

asus-wmi registers the hwmon device `asus_custom_fan_curve` under `/sys/devices/platform/asus-nb-wmi/` on
the ROG and TUF laptops whose firmware takes custom curves. Each fan (1 CPU, 2 GPU, 3 middle) has eight
points, `pwmN_auto_point[1-8]_temp` (°C) and `pwmN_auto_point[1-8]_pwm` (0–255), and `pwmN_enable`:
`1` runs the custom curve, `2` the firmware's curve, `3` the firmware's curve with the factory points read
back. The kernel refuses a curve whose temperatures or speeds go down, turns the curve off whenever a point
is written (so `pwmN_enable` is written last), and turns every custom curve off when the power mode
changes. It keeps its own enabled flag and does not write the curves again after a resume.

* Without asusd the curves go through the helper and are persistent: written after the power mode at
  boot and after resume (always, see write_again), and again after Laptux changes the power mode
  (laptux.core.model.REAPPLY_AFTER).
* With asusd, Laptux goes through its D-Bus interface `xyz.ljones.FanCurves`, which keeps one set of curves
  per power mode and applies it when the mode changes. Laptux shows and changes the curves of the current
  power mode. The points travel as asusd's `CurveData` (fan, pwm[8], temp[8], enabled); the signature is
  taken from asusd's own answer and the fan field is sent back as asusd wrote it.
* While asusd runs or is enabled but does not answer, the asusd backend keeps the setting and refuses
  changes, so the helper never writes a file asusd owns (as for the charge limit, backends.py).
"""

from __future__ import annotations

import json
import os
import re

from ...core import curves, sysfs
from ...core.commands import DemoStore, run
from ...core.curves import Curve
from ...core.features import CURVE, Feature, FeatureError
from ...core.i18n import N_, _
from . import dbus
from .backends import unreachable
from .dbus import ASUSD, ASUSD_FAN_CURVES

PLATFORM = "/sys/devices/platform/asus-nb-wmi"
HWMON = PLATFORM + "/hwmon/hwmon*"
NAME = "asus_custom_fan_curve"
POINTS = 8
#: Fan roles and their numbers (asus-wmi FAN_CURVE_DEV_CPU, _GPU, _MID; asusctl FanCurvePU CPU, GPU, MID).
FANS = {"cpu": 1, "gpu": 2, "mid": 3}
#: asusd's CurveData as busctl names it: the fan (string or number), two byte arrays, a boolean.
CURVE_DATA = re.compile(r"\([suy]ayayb\)")


def curve_hwmon() -> str | None:
    for directory in sysfs.glob(HWMON):
        if sysfs.read(os.path.join(directory, "name")) == NAME:
            return directory
    return None


def has_curve(role: str) -> bool:
    directory = curve_hwmon()
    return directory is not None and sysfs.exists(os.path.join(directory, f"pwm{FANS[role]}_enable"))


class _FanCurve(Feature):
    category = "device"
    kind = CURVE
    role = ""

    def curve_size(self) -> int:
        return POINTS


class _SysfsFanCurve(_FanCurve):
    persist = True
    backend = "asus-wmi: asus_custom_fan_curve"

    def _file(self, name: str) -> str | None:
        directory = curve_hwmon()
        return None if directory is None else os.path.join(directory, name)

    def _enable(self) -> str | None:
        return self._file(f"pwm{FANS[self.role]}_enable")

    def available(self) -> bool:
        return has_curve(self.role)

    def points(self) -> tuple[tuple[int, int], ...] | None:
        """The points the driver holds: the factory points until a curve was written."""
        number, found = FANS[self.role], []
        for index in range(1, POINTS + 1):
            temperature = sysfs.read_int(self._file(f"pwm{number}_auto_point{index}_temp"))
            raw = sysfs.read_int(self._file(f"pwm{number}_auto_point{index}_pwm"))
            if temperature is None or raw is None:
                return None
            found.append((temperature, curves.raw_to_percent(raw)))
        return tuple(found)

    def get(self):
        enable = sysfs.read_int(self._enable())
        if enable is None:
            return None
        if enable != 1:
            return curves.FIRMWARE
        points = self.points()
        return None if points is None else Curve(points)

    def set(self, value) -> None:
        enable = self._enable()
        if value.firmware:
            sysfs.write(enable, "2")
            return
        number = FANS[self.role]
        for index, (temperature, speed) in enumerate(value.points, start=1):
            sysfs.write(self._file(f"pwm{number}_auto_point{index}_pwm"), str(curves.percent_to_raw(speed)))
            sysfs.write(self._file(f"pwm{number}_auto_point{index}_temp"), str(temperature))
        sysfs.write(enable, "1")  # last: every point write turns the curve off
        if sysfs.read_int(enable) != 1:
            raise FeatureError(_("The firmware did not take the fan curve."))

    def write_again(self, value) -> bool:
        return not value.firmware  # the driver's enabled flag may outlive the firmware's curve


class _AsusdFanCurve(_FanCurve):
    privileged = False
    persist = False  # asusd keeps the curves and applies them itself
    backend = "asusd (D-Bus)"
    via = ASUSD.unit

    def _profile(self) -> int | None:
        return dbus.number(dbus.get_property(ASUSD, "PlatformProfile"))

    def _curves(self, profile: int) -> tuple[str, list] | None:
        """(asusd's CurveData signature, its curves) for one power mode, or None."""
        answer = dbus.call_json(ASUSD_FAN_CURVES, "FanCurveData", "u", str(profile))
        if answer is None:
            return None
        signature, data = str(answer.get("type", "")), answer.get("data")
        if not signature.startswith("a") or not CURVE_DATA.fullmatch(signature[1:]) or not isinstance(data, list):
            return None
        if len(data) == 1 and isinstance(data[0], list) and data[0] and isinstance(data[0][0], list):
            data = data[0]  # busctl wraps the method's answers in a list
        return signature[1:], data

    def _entry(self):
        """(power mode, signature, [fan, pwm, temp, enabled]) of this fan in the current mode, or None."""
        profile = self._profile()
        found = None if profile is None else self._curves(profile)
        if found is None:
            return None
        signature, entries = found
        names = (self.role, str(FANS[self.role] - 1))  # FanCurvePU as a string ("CPU") or a number (0)
        for entry in entries:
            if (isinstance(entry, list) and len(entry) == 4 and str(entry[0]).lower() in names
                    and len(entry[1]) == POINTS and len(entry[2]) == POINTS):
                return profile, signature, entry
        return None

    def available(self) -> bool:
        return self._entry() is not None or (dbus.owns(ASUSD) and has_curve(self.role))

    def get(self):
        found = self._entry()
        if found is None:
            return None
        _fan, pwm, temperatures, enabled = found[2]
        if not enabled:
            return curves.FIRMWARE
        points = zip(temperatures, pwm, strict=True)
        return Curve(tuple((int(t), curves.raw_to_percent(int(raw))) for t, raw in points))

    def set(self, value) -> None:
        found = self._entry()
        if found is None:
            raise unreachable("asusd", "asusctl")
        profile, signature, (fan, pwm, temperatures, _enabled) = found
        if value.firmware:  # asusd keeps the points and turns the curve off
            entry = [fan, [int(x) for x in pwm], [int(x) for x in temperatures], False]
        else:
            entry = [fan, [curves.percent_to_raw(s) for _t, s in value.points], [t for t, _s in value.points], True]
        if sysfs.is_fake():
            self._demo_store(profile, signature, entry)
            return
        args = ["u" + signature, str(profile), str(fan),
                str(POINTS), *(str(x) for x in entry[1]), str(POINTS), *(str(x) for x in entry[2]),
                "true" if entry[3] else "false"]
        run(["busctl", "--system", "call", ASUSD_FAN_CURVES.bus, ASUSD_FAN_CURVES.path, ASUSD_FAN_CURVES.interface,
             "SetFanCurve", *args], timeout=10)

    def _demo_store(self, profile: int, signature: str, entry: list) -> None:
        """Demo mode: asusd keeps the curve for this power mode (`FanCurveData u <mode>` in the store)."""
        _signature, entries = self._curves(profile) or (signature, [])
        entries = [entry if str(e[0]) == str(entry[0]) else e for e in entries]
        answer = {"type": "a" + signature, "data": [entries]}
        DemoStore.set(dbus.demo_key(ASUSD_FAN_CURVES, "FanCurveData", "u", str(profile)), json.dumps(answer))


_TITLES = {
    "cpu": (N_("CPU fan curve"), N_("The CPU fan's speed at each temperature, run by the firmware.")),
    "gpu": (N_("GPU fan curve"), N_("The GPU fan's speed at each temperature, run by the firmware.")),
    "mid": (N_("Middle fan curve"), N_("The middle fan's speed at each temperature, run by the firmware.")),
}


class CpuFanCurve(_SysfsFanCurve):
    id, role = "fan.cpu_curve", "cpu"
    title, subtitle = _TITLES["cpu"]


class GpuFanCurve(_SysfsFanCurve):
    id, role = "fan.gpu_curve", "gpu"
    title, subtitle = _TITLES["gpu"]


class MidFanCurve(_SysfsFanCurve):
    id, role = "fan.mid_curve", "mid"
    title, subtitle = _TITLES["mid"]


class AsusdCpuFanCurve(_AsusdFanCurve):
    id, role = "fan.cpu_curve", "cpu"
    title, subtitle = _TITLES["cpu"]


class AsusdGpuFanCurve(_AsusdFanCurve):
    id, role = "fan.gpu_curve", "gpu"
    title, subtitle = _TITLES["gpu"]


class AsusdMidFanCurve(_AsusdFanCurve):
    id, role = "fan.mid_curve", "mid"
    title, subtitle = _TITLES["mid"]
