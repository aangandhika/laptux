"""Fan control of the `acer` hwmon device (`/sys/devices/platform/acer-wmi/hwmon/hwmon<N>/`).

Since Linux 6.19, acer-wmi gives the models with fan control `pwm1_enable` (CPU fan) and `pwm2_enable`
(GPU fan): `0` is the Turbo fan mode (full speed), `1` a custom speed from `pwm1`/`pwm2`, `2`
automatic. Laptux offers Turbo or automatic for both fans as `fan.boost`. Custom speeds would need a fan
curve (roadmap PK-X03), so they are shown as an unknown state and never written. Standard hwmon
attributes of a mainline driver: stable.
"""

from __future__ import annotations

import os

from ...core import sysfs
from ...core.features import TOGGLE, Feature
from ...core.i18n import N_

HWMON = "/sys/devices/platform/acer-wmi/hwmon/hwmon*"
ENABLES = ("pwm1_enable", "pwm2_enable")
TURBO, CUSTOM, AUTOMATIC = "0", "1", "2"


def acer_hwmon() -> str | None:
    for directory in sysfs.glob(HWMON):
        if sysfs.read(os.path.join(directory, "name")) == "acer":
            return directory
    return None


class TurboFans(Feature):
    id = "fan.boost"
    category = "device"
    kind = TOGGLE
    persist = False
    title = N_("Maximum fan speed")
    subtitle = N_("Runs the fans at full speed. Loud. Turn it off to give control back to the firmware.")
    backend = "acer-wmi: pwm*_enable"

    def _attrs(self) -> list[str]:
        directory = acer_hwmon()
        if directory is None:
            return []
        return [path for path in (os.path.join(directory, name) for name in ENABLES) if sysfs.exists(path)]

    def _values(self) -> list[str | None]:
        return [sysfs.read(path) for path in self._attrs()]

    def available(self) -> bool:
        values = self._values()
        return bool(values) and all(value in (TURBO, CUSTOM, AUTOMATIC) for value in values)

    def get(self):
        values = set(self._values())
        if values == {TURBO}:
            return True
        if values == {AUTOMATIC}:
            return False
        return None  # custom speeds, or the fans disagree: set by another tool

    def set(self, value) -> None:
        attrs = self._attrs()
        if not attrs:
            sysfs.write(None, value)  # the fans vanished: the usual "no longer available" error
        for path in attrs:
            sysfs.write(path, TURBO if value else AUTOMATIC)
