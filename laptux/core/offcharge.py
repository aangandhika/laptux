"""Charge to full while the laptop is off (SPEC.md §11.6).

A charging mode such as Lenovo's Conservation mode lives in the firmware, so it also holds while the
laptop is off: on Windows the user has to turn it off before shutting down to get a full battery.
With "Charge to full while off" on, the helper lifts the limit when the system powers off (not on a
reboot) and remembers the mode in state.json; the restore at the next start puts it back, even when
re-applying saved settings is turned off.

Only `battery.charge_mode` is lifted. Start/stop thresholds are not: a start threshold above the
battery level would keep it from charging, and no hardware report shows how each firmware behaves.
"""

from __future__ import annotations

from . import sysfs
from .commands import CommandError, DemoStore, run
from .features import Feature

CHARGE_MODE = "battery.charge_mode"
#: The mode the helper writes at power off: charges to 100 %.
FULL = "standard"
#: Modes that keep the battery below 100 % (laptux.backends.generic.battery names them).
LIMITING = frozenset({"conservation", "adaptive", "custom", "bypass"})


def offered(feature: Feature | None, choices: list[str]) -> bool:
    """Can this charging mode be lifted at power off? `choices` are the values the hardware offers."""
    if feature is None or not feature.privileged or not feature.persist:
        return False
    return FULL in choices and any(value in LIMITING for value in choices)


def to_lift(feature: Feature | None) -> str | None:
    """The value to put back at the next start when the current mode is limiting, else None."""
    if feature is None:
        return None
    try:
        current = feature.get()
        choices = [choice.value for choice in feature.choices()]
    except Exception:  # noqa: BLE001 - unreadable: leave it alone
        return None
    if current not in LIMITING or not offered(feature, choices):
        return None
    return feature.to_str(current)


def powering_off() -> bool:
    """Is the system powering off right now (and not rebooting, halting or suspending)?

    Called from the stop command of `laptux-shutdown.service`: during a power off systemd has a start
    job queued for poweroff.target. Demo mode reads the answer from the demo store (`job:poweroff`).
    """
    if sysfs.is_fake():
        return bool(DemoStore.get("job:poweroff", False))
    try:
        lines = run(["systemctl", "list-jobs", "--no-legend", "--plain"], timeout=5, check=False).stdout
    except CommandError:
        return False
    for line in lines.splitlines():
        fields = line.split()
        if len(fields) >= 3 and fields[1] == "poweroff.target" and fields[2] == "start":
            return True
    return False
