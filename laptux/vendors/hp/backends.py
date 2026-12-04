"""Fan control of the `hp-wmi` hwmon device (`/sys/devices/platform/hp-wmi/hwmon/hwmon<N>/`, name `hp`).

`pwm1_enable` takes `0` (maximum speed; the driver re-sends it every 90 seconds), `1` (manual, only on
boards with fan control data) or `2` (automatic, the default). Laptux offers maximum or automatic as
`fan.boost`. Manual speeds would need a fan curve (roadmap PK-X03), so `1` is shown as an unknown
state and never written. Experimental until a hardware report confirms it (SPEC.md §17).
"""

from __future__ import annotations

import os

from ...core import sysfs
from ...core.features import EXPERIMENTAL, TOGGLE, Feature
from ...core.i18n import N_

HWMON = "/sys/devices/platform/hp-wmi/hwmon/hwmon*"
MAXIMUM, AUTOMATIC, MANUAL = "0", "2", "1"


def hp_hwmon() -> str | None:
    for directory in sysfs.glob(HWMON):
        if sysfs.read(os.path.join(directory, "name")) == "hp":
            return directory
    return None


class MaxFanSpeed(Feature):
    id = "fan.boost"
    category = "device"
    kind = TOGGLE
    tier = EXPERIMENTAL
    persist = False
    title = N_("Maximum fan speed")
    subtitle = N_("Runs the fans at full speed. Loud. Turn it off to give control back to the firmware.")
    backend = "hp-wmi: pwm1_enable"

    def _attr(self) -> str | None:
        directory = hp_hwmon()
        return os.path.join(directory, "pwm1_enable") if directory else None

    def available(self) -> bool:
        return sysfs.read(self._attr()) in (MAXIMUM, MANUAL, AUTOMATIC)

    def get(self):
        value = sysfs.read(self._attr())
        return None if value not in (MAXIMUM, AUTOMATIC) else value == MAXIMUM  # manual: set by another tool

    def set(self, value) -> None:
        sysfs.write(self._attr(), MAXIMUM if value else AUTOMATIC)
