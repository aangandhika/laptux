"""Fan boost of the `alienware-wmi` hwmon device (AWCC interface, Linux 6.16 and later).

The driver registers the hwmon device `alienware_wmi` under its WMAX WMI device:
`/sys/bus/wmi/devices/A70591CE-A997-11DA-B012-B622A1EF5492*/hwmon/hwmon<N>/` (the GUID names the WMI
interface and is the same on every model). Each fan has `fan<N>_boost`, 0 to 255, and the firmware runs
it at about base + boost / 255 × (max − base): 0 keeps the firmware's own curve, 255 is full speed.

Laptux offers the boost in percent per fan role (SPEC.md §9): `fan.cpu_boost` for every fan the driver
labels as a CPU fan, `fan.gpu_boost` for the GPU fans. Fans of one role get the same value. The driver
keeps the boost across suspend, but not across a restart, and the boost is not restored at boot.
"""

from __future__ import annotations

import os

from ...core import sysfs
from ...core.features import RANGE, Feature
from ...core.i18n import N_, _

WMAX = "/sys/bus/wmi/devices/A70591CE-A997-11DA-B012-B622A1EF5492*"
HWMON = WMAX + "/hwmon/hwmon*"
BOOST = HWMON + "/fan[1-6]_boost"
FANS = range(1, 7)
RAW_MAX = 255
#: Fan labels per role. Linux 6.16 named a fan after its temperature sensor; 6.17 and later after the fan type.
ROLES = {
    "cpu": ("CPU Fan", "Processor Fan"),
    "gpu": ("GPU Fan", "Video Fan"),
}


def awcc_hwmon() -> str | None:
    for directory in sysfs.glob(HWMON):
        if sysfs.read(os.path.join(directory, "name")) == "alienware_wmi":
            return directory
    return None


def boost_files(role: str) -> list[str]:
    """The `fan<N>_boost` files of every fan the driver labels with this role."""
    directory = awcc_hwmon()
    if directory is None:
        return []
    found = []
    for number in FANS:
        boost = os.path.join(directory, f"fan{number}_boost")
        if sysfs.read(os.path.join(directory, f"fan{number}_label")) in ROLES[role] and sysfs.exists(boost):
            found.append(boost)
    return found


def to_percent(raw: int) -> int:
    return round(min(max(raw, 0), RAW_MAX) * 100 / RAW_MAX)


def to_raw(percent: int) -> int:
    return round(percent * RAW_MAX / 100)


class _FanBoost(Feature):
    category = "device"
    kind = RANGE
    persist = False
    backend = "alienware-wmi: fan*_boost"
    role = ""

    def _values(self) -> list[int]:
        values = [sysfs.read_int(path) for path in boost_files(self.role)]
        return [value for value in values if value is not None]

    def available(self) -> bool:
        return bool(self._values())

    def bounds(self) -> tuple[int, int, int]:
        return (0, 100, 5)

    def get(self):
        values = self._values()
        return to_percent(max(values)) if values else None  # fans of one role that disagree: the highest

    def set(self, value) -> None:
        files = boost_files(self.role)
        if not files:
            sysfs.write(None, value)  # the fans vanished: the usual "no longer available" error
        for path in files:
            sysfs.write(path, str(to_raw(int(value))))

    def describe_value(self, value) -> str:
        if value is None:
            return super().describe_value(value)
        return _("{percent}%").format(percent=value)


class CpuFanBoost(_FanBoost):
    id = "fan.cpu_boost"
    role = "cpu"
    title = N_("CPU fan boost")
    subtitle = N_("Raises the CPU fans above the firmware's speed. 0% keeps the firmware's curve, 100% is full speed.")


class GpuFanBoost(_FanBoost):
    id = "fan.gpu_boost"
    role = "gpu"
    title = N_("GPU fan boost")
    subtitle = N_("Raises the GPU fans above the firmware's speed. 0% keeps the firmware's curve, 100% is full speed.")
