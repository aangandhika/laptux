"""Other tools that change the same settings as Laptux (roadmap package PK-X02).

Two programs that write one setting undo each other's changes, and the user sees a setting that
"does not stick". Each check names the tool, the feature IDs both touch and what to do about it.

Everything is read through `laptux.core.sysfs` (configuration files) and one `systemctl is-active`
call, so the checks also run on recorded laptops: there the service states come from the demo
store (`service:<unit>` = `active`) and UPower's state from `upower:ChargeThresholdEnabled`.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass

from . import sysfs
from .commands import CommandError, DemoStore, output, run
from .i18n import _

WARN, INFO = "warn", "info"

UNITS = (
    "tlp.service", "power-profiles-daemon.service",
)


@dataclass(frozen=True)
class Conflict:
    tool: str
    #: Feature IDs that both the tool and Laptux change.
    features: tuple[str, ...]
    title: str
    #: What to do about it.
    detail: str
    level: str = WARN


def unit_states(units=UNITS) -> dict[str, str]:
    """`systemctl is-active` for every unit at once ("active", "inactive", "failed", ... or "unknown")."""
    if sysfs.is_fake():
        return {unit: str(DemoStore.get(f"service:{unit}", "inactive")) for unit in units}
    try:
        lines = run(["systemctl", "is-active", *units], timeout=3, check=False).stdout.split()
    except CommandError:
        lines = []
    return {unit: lines[i] if i < len(lines) else "unknown" for i, unit in enumerate(units)}


def _config_lines(paths: list[str], pattern: str) -> list[str]:
    """`file: line` for every line of these configuration files that matches."""
    hits = []
    for path in paths:
        text = sysfs.read(path)
        for line in (text or "").splitlines():
            line = line.strip()
            if re.match(pattern, line):
                hits.append(f"{os.path.basename(path)}: {line}")
    return hits


def tlp_files() -> list[str]:
    return [sysfs.path("/etc/tlp.conf"), *sysfs.glob("/etc/tlp.d/*.conf")]


def _upower_threshold_enabled() -> bool | None:
    if sysfs.is_fake():
        stored = DemoStore.get("upower:ChargeThresholdEnabled")
        return None if stored is None else str(stored) == "true"
    devices = output(["busctl", "--system", "call", "org.freedesktop.UPower", "/org/freedesktop/UPower",
                      "org.freedesktop.UPower", "EnumerateDevices"], timeout=3) or ""
    for obj in re.findall(r'"(/org/freedesktop/UPower/devices/battery_[^"]+)"', devices):
        text = output(["busctl", "--system", "get-property", "org.freedesktop.UPower", obj,
                       "org.freedesktop.UPower.Device", "ChargeThresholdEnabled"], timeout=3)
        if text:
            return text.strip().endswith("true")
    return None


EXTENSION_NAMES = ("Battery-Health-Charging", "battery-health-charging", "ideapad", "conservation",
                   "preserve-battery-health", "batterythreshold", "thinkpad-battery-threshold")


def _conflicting_extensions() -> list[str]:
    found = []
    for base in (os.path.expanduser("~/.local/share/gnome-shell/extensions"), "/usr/share/gnome-shell/extensions"):
        for entry in sysfs.glob(os.path.join(base, "*")):
            lowered = os.path.basename(entry).lower()
            if any(n.lower() in lowered for n in EXTENSION_NAMES):
                found.append(os.path.basename(entry))
    return found


THRESHOLDS = ("battery.charge_start_threshold", "battery.charge_end_threshold")
CHARGING = ("battery.charge_mode", *THRESHOLDS)


def find(detected: dict | None = None, slow: bool = True) -> list[Conflict]:
    """Every conflict on this machine. `slow=False` skips the UPower query (the dashboard)."""
    detected = detected or {}
    states = unit_states()
    active = {unit for unit, state in states.items() if state == "active"}
    found: list[Conflict] = []

    tlp_hits = _config_lines(tlp_files(), r"^(START|STOP)_CHARGE_THRESH_BAT\d+\s*=")
    if tlp_hits and "tlp.service" in active:
        found.append(Conflict("TLP", THRESHOLDS, _("TLP also controls battery charging"),
                              _("Remove these TLP settings or let only one tool manage charging: {lines}")
                              .format(lines="; ".join(tlp_hits))))
    if slow and _upower_threshold_enabled():
        found.append(Conflict("UPower", CHARGING, _("GNOME “Preserve Battery Health” is on"),
                              _("UPower applies it at startup. That is fine with a charge limit, but if you want "
                                "full or fast charging here, turn it off in Settings → Power."), INFO))
    extensions = _conflicting_extensions()
    if extensions:
        found.append(Conflict("GNOME Shell", CHARGING, _("Battery extensions may fight over the same setting"),
                              ", ".join(extensions)))
    if {"tlp.service", "power-profiles-daemon.service"} <= active:
        found.append(Conflict("TLP", ("power.profile",), _("TLP and power-profiles-daemon are both running"),
                              _("They override each other. Keep only one of them enabled.")))
    return found
