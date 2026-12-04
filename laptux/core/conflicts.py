"""Other tools that change the same settings as Laptux (roadmap package PK-X02).

Two programs that write one setting undo each other's changes, and the user sees a setting that
"does not stick". Each check names the tool, the feature IDs both touch and what to do about it.

Everything is read through `laptux.core.sysfs` (configuration files) and two `systemctl` calls
(`is-active`, `is-enabled`), so the checks also run on recorded laptops: there the demo store answers
(`service:<unit>` = `active`, `enabled:<unit>` = `enabled`, `upower:ChargeThresholdEnabled`).

A daemon that owns the power-profiles D-Bus service (power-profiles-daemon, tlp-pd, tuned-ppd) is
not a conflict by itself: Laptux then changes the power mode through it.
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
    "tlp.service", "tlp-pd.service", "power-profiles-daemon.service", "tuned.service", "tuned-ppd.service",
    "auto-cpufreq.service", "com.system76.PowerDaemon.service", "asusd.service", "supergfxd.service",
    "damx-daemon.service", "DAMX-Daemon.service", "gigacenter-daemon.service",
)
AUTO_CPUFREQ_CONF = "/etc/auto-cpufreq.conf"


@dataclass(frozen=True)
class Conflict:
    tool: str
    #: Feature IDs that both the tool and Laptux change.
    features: tuple[str, ...]
    title: str
    #: What to do about it.
    detail: str
    level: str = WARN


def unit_states(units=UNITS, verb: str = "is-active") -> dict[str, str]:
    """`systemctl is-active` (or `is-enabled`) for every unit at once; "unknown" when systemctl fails."""
    if sysfs.is_fake():
        key, default = ("service", "inactive") if verb == "is-active" else ("enabled", "disabled")
        return {unit: str(DemoStore.get(f"{key}:{unit}", default)) for unit in units}
    try:
        lines = run(["systemctl", verb, *units], timeout=3, check=False).stdout.split()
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
POWER = ("power.profile",)


def _writes_platform_profile(detected: dict) -> bool:
    """Laptux sets the power mode through /sys/firmware/acpi/platform_profile itself (no profiles daemon)."""
    from ..backends.generic.power import PlatformProfile

    return isinstance(detected.get("power.profile"), PlatformProfile)


def _not_via(detected: dict, feature_ids: tuple[str, ...], unit: str, empty: bool = True) -> tuple[str, ...]:
    """The IDs Laptux changes around the daemon `unit` (not through it). With none of them detected: all
    of them if `empty`, else none."""
    present = [fid for fid in feature_ids if fid in detected]
    if not present:
        return feature_ids if empty else ()
    return tuple(fid for fid in present if getattr(detected[fid], "via", "") != unit)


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
        found.append(Conflict("TLP", POWER, _("TLP and power-profiles-daemon are both running"),
                              _("They override each other. Keep only one of them enabled.")))
    if "tlp.service" in active and "tlp-pd.service" not in active and _writes_platform_profile(detected):
        found.append(Conflict("TLP", POWER, _("TLP also sets the power mode"),
                              _("TLP changes platform_profile when the power source changes. Enable tlp-pd so that "
                                "Laptux and the desktop switch TLP's profiles, or let only one tool set the power "
                                "mode.")))

    if "auto-cpufreq.service" in active:
        conf = [sysfs.path(AUTO_CPUFREQ_CONF)]
        if "power-profiles-daemon.service" in active:
            found.append(Conflict("auto-cpufreq", POWER, _("auto-cpufreq and power-profiles-daemon are both running"),
                                  _("They override each other's CPU settings. auto-cpufreq asks to mask "
                                    "power-profiles-daemon; keep only one of them.")))
        profile_lines = _config_lines(conf, r"^platform_profile\s*=")
        if profile_lines:
            found.append(Conflict("auto-cpufreq", POWER, _("auto-cpufreq also sets the power mode"),
                                  _("Remove platform_profile from /etc/auto-cpufreq.conf or let only one tool set the "
                                    "power mode: {lines}").format(lines="; ".join(profile_lines))))
        threshold_lines = _config_lines(conf, r"^enable_thresholds\s*=\s*true")
        if threshold_lines:
            found.append(Conflict("auto-cpufreq", THRESHOLDS, _("auto-cpufreq also controls battery charging"),
                                  _("Turn enable_thresholds off in /etc/auto-cpufreq.conf or let only one tool manage "
                                    "charging.")))

    if "tuned.service" in active and "tuned-ppd.service" not in active and _writes_platform_profile(detected):
        found.append(Conflict("TuneD", POWER, _("TuneD runs without tuned-ppd"),
                              _("TuneD profiles can change the power mode behind Laptux's back. Install tuned-ppd so "
                                "that Laptux and the desktop switch TuneD profiles, or let only one tool set the power "
                                "mode.")))
    enabled = unit_states(("power-profiles-daemon.service", "tuned-ppd.service"), "is-enabled")
    if all(state == "enabled" for state in enabled.values()):
        found.append(Conflict("TuneD", POWER, _("power-profiles-daemon and tuned-ppd are both enabled"),
                              _("Both provide the same power profiles service, and only one can run. Disable one of "
                                "them.")))

    if "com.system76.PowerDaemon.service" in active:
        found.append(Conflict("system76-power", (*POWER, *THRESHOLDS), _("system76-power also manages power"),
                              _("It sets power profiles, and charge thresholds on System76 laptops. Let only one tool "
                                "change them.")))
    if "asusd.service" in active:
        around = _not_via(detected, (*POWER, *THRESHOLDS), "asusd.service")
        if around:
            found.append(Conflict("asusd", around, _("asusd also manages this laptop"),
                                  _("asusd sets the charge limit and the power mode. Change them with asusctl, or "
                                    "stop asusd before you change them here.")))
    if active & {"damx-daemon.service", "DAMX-Daemon.service"}:  # the second is its older name
        found.append(Conflict("Div Acer Manager Max", (*POWER, "fan.boost", "battery.charge_mode"),
                              _("Div Acer Manager Max also manages this laptop"),
                              _("Its daemon sets the power mode, the fan speeds and the battery limiter through "
                                "Linuwu-Sense. Use one app at a time, or stop damx-daemon before you change them "
                                "here.")))
    if "gigacenter-daemon.service" in active:
        found.append(Conflict("GigaCenter", ("battery.charge_end_threshold", "fan.mode"),
                              _("GigaCenter also changes the charge limit and fan mode"),
                              _("It writes the embedded controller directly, so the values gigabyte-laptop-wmi and "
                                "Laptux show can be wrong. Use one app at a time, or stop gigacenter-daemon.")))
    if "supergfxd.service" in active and _not_via(detected, ("gpu.mode",), "supergfxd.service", empty=False):
        found.append(Conflict("supergfxd", ("gpu.mode",), _("supergfxd also switches the GPU mode"),
                              _("Change the GPU mode with supergfxctl, or stop supergfxd before you change it here.")))
    return found
