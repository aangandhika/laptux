"""Backends of the template plugin: one per setting the brand's driver offers.

The example is an on/off attribute of a made-up driver `example-laptop`. Keep the rules of
SPEC.md §9 in mind:

* Read every path through `laptux.core.sysfs` (it makes fixtures and demo mode work).
* `available()` checks the attribute itself, so a missing or older driver hides the setting.
* `tier = EXPERIMENTAL` for attributes that only an out-of-tree driver has; those are never `persist`.
* `persist = True` only when the firmware forgets the value at boot and re-applying it is safe.
* Choices come from the hardware whenever the driver lists them.
"""

from __future__ import annotations

from ...core import sysfs
from ...core.features import STABLE, SysfsToggle
from ...core.i18n import N_

PLATFORM = "/sys/devices/platform/example-laptop"


def platform_attr(name: str) -> str | None:
    candidate = sysfs.path(f"{PLATFORM}/{name}")
    return candidate if sysfs.exists(candidate) else None


class ExampleFnLock(SysfsToggle):
    id = "keyboard.fn_lock"
    category = "input"
    title = N_("Fn Lock")
    subtitle = N_("Swaps the F1–F12 row between hotkeys and standard function keys.")
    backend = "example-laptop: fn_lock"
    tier = STABLE
    persist = False

    def attr(self):
        return platform_attr("fn_lock")
