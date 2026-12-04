"""Settings of the `huawei-wmi` platform device."""

from __future__ import annotations

from ...core import sysfs
from ...core.features import SysfsToggle
from ...core.i18n import N_

PLATFORM = "/sys/devices/platform/huawei-wmi"


def platform_attr(name: str) -> str | None:
    candidate = sysfs.path(f"{PLATFORM}/{name}")
    return candidate if sysfs.exists(candidate) else None


class HuaweiFnLock(SysfsToggle):
    """`fn_lock_state` reads -1 while the firmware reports no state; only 0 and 1 count."""

    id = "keyboard.fn_lock"
    category = "input"
    title = N_("Fn Lock")
    subtitle = N_("Swaps the F1–F12 row between hotkeys and standard function keys.")
    backend = "huawei-wmi: fn_lock_state"

    def attr(self):
        return platform_attr("fn_lock_state")

    def available(self) -> bool:
        return sysfs.read(self.attr()) in ("0", "1")

    def get(self):
        value = sysfs.read(self.attr())
        return None if value not in ("0", "1") else value == "1"
