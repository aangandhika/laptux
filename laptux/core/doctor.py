"""Diagnostics: what is supported, what is missing, and what may conflict."""

from __future__ import annotations

import glob
import os
import re
from dataclasses import dataclass

from .. import ISSUES, __version__
from ..backends.generic.power_supply import battery_dirs
from . import paths, registry, sysfs
from .commands import output, which
from .device import device_info, system_info
from .i18n import _
from .model import END_THRESHOLD

OK, INFO, WARN, ERROR = "ok", "info", "warn", "error"


@dataclass
class Check:
    level: str
    title: str
    detail: str = ""


def _systemd_active(unit: str) -> bool:
    return output(["systemctl", "is-active", unit], timeout=3) == "active"


def _tlp_charge_settings() -> list[str]:
    hits = []
    for conf in ["/etc/tlp.conf", *sorted(glob.glob("/etc/tlp.d/*.conf"))]:
        try:
            with open(conf, encoding="utf-8", errors="replace") as handle:
                for line in handle:
                    line = line.strip()
                    if re.match(r"^(START|STOP)_CHARGE_THRESH_BAT\d+\s*=", line):
                        hits.append(f"{os.path.basename(conf)}: {line}")
        except OSError:
            continue
    return hits


def _upower_threshold_enabled() -> bool | None:
    devices = output(["busctl", "--system", "call", "org.freedesktop.UPower", "/org/freedesktop/UPower",
                      "org.freedesktop.UPower", "EnumerateDevices"], timeout=3) or ""
    for obj in re.findall(r'"(/org/freedesktop/UPower/devices/battery_[^"]+)"', devices):
        text = output(["busctl", "--system", "get-property", "org.freedesktop.UPower", obj,
                       "org.freedesktop.UPower.Device", "ChargeThresholdEnabled"], timeout=3)
        if text:
            return text.strip().endswith("true")
    return None


def _conflicting_extensions() -> list[str]:
    names = ("Battery-Health-Charging", "battery-health-charging", "ideapad", "conservation",
             "preserve-battery-health", "batterythreshold", "thinkpad-battery-threshold")
    found = []
    for base in (os.path.expanduser("~/.local/share/gnome-shell/extensions"), "/usr/share/gnome-shell/extensions"):
        for entry in sorted(glob.glob(os.path.join(base, "*"))):
            lowered = os.path.basename(entry).lower()
            if any(n.lower() in lowered for n in names):
                found.append(os.path.basename(entry))
    return found


def run_checks() -> list[Check]:
    checks: list[Check] = []
    dev = device_info()
    sysinfo = system_info()
    detected = {f.id: f for f in registry.detect(experimental=True)}

    if dev.is_lenovo:
        checks.append(Check(OK, _("Lenovo laptop detected"), f"{dev.display_name} ({dev.machine_type})"))
    else:
        checks.append(Check(INFO, _("This is not a Lenovo laptop"),
                            _("Generic Linux interfaces will still be used where available.")))

    major_minor = sysinfo.kernel_version
    checks.append(Check(INFO, _("Kernel {version}").format(version=sysinfo.kernel)))

    charge = detected.get("battery.charge_mode")
    if charge is not None:
        values = [c.value for c in charge.choices()]
        checks.append(Check(OK, _("Battery charging mode is supported"), charge.backend))
        if dev.is_lenovo and "rapid" not in values:
            if major_minor < (6, 19):
                checks.append(Check(INFO, _("Rapid Charge needs Linux 6.19 or newer")))
            else:
                checks.append(Check(INFO, _("This model does not report Rapid Charge support")))
        if getattr(charge, "legacy_interface", False):
            checks.append(Check(INFO, _("Using the legacy conservation_mode interface"),
                                _("Linux 6.17 and newer use the standard charge_types interface instead.")))
    elif END_THRESHOLD in detected:
        checks.append(Check(OK, _("Battery charge thresholds are supported"), detected[END_THRESHOLD].backend))
    elif battery_dirs():
        if dev.is_lenovo and dev.series in ("ideapad", "legion", "loq", "yoga", "thinkbook", "lenovo"):
            if "ideapad_laptop" not in sysinfo.modules:
                checks.append(Check(ERROR, _("The ideapad_laptop driver is not loaded"),
                                    _("Try: sudo modprobe ideapad_laptop")))
            else:
                checks.append(Check(WARN, _("No battery charge control found"),
                                    _("Your firmware may not offer Conservation mode to Linux.")))
        elif dev.series == "thinkpad" and "thinkpad_acpi" not in sysinfo.modules:
            checks.append(Check(ERROR, _("The thinkpad_acpi driver is not loaded"),
                                _("Try: sudo modprobe thinkpad_acpi")))
        else:
            checks.append(Check(WARN, _("No battery charge control found")))
    else:
        checks.append(Check(INFO, _("No battery found")))

    if "power.profile" in detected:
        checks.append(Check(OK, _("Power modes are supported"), detected["power.profile"].backend))
    else:
        checks.append(Check(INFO, _("No power mode interface found"),
                            _("Install power-profiles-daemon or check the platform_profile driver.")))

    if "legion_laptop" not in sysinfo.modules and dev.series in ("legion", "loq"):
        checks.append(Check(INFO, _("Custom fan curves are not managed here"),
                            _("For fan curves on Legion/LOQ see the LenovoLegionLinux project.")))

    if not sysfs.is_fake():
        tlp_hits = _tlp_charge_settings()
        if tlp_hits and _systemd_active("tlp.service"):
            checks.append(Check(WARN, _("TLP also controls battery charging"),
                                _("Remove these TLP settings or let only one tool manage charging: {lines}")
                                .format(lines="; ".join(tlp_hits))))
        if _upower_threshold_enabled():
            checks.append(Check(INFO, _("GNOME “Preserve Battery Health” is on"),
                                _("UPower applies it at startup. That is fine with Conservation mode, but if you "
                                  "choose Standard or Rapid here, turn it off in Settings → Power.")))
        extensions = _conflicting_extensions()
        if extensions:
            checks.append(Check(WARN, _("Battery extensions may fight over the same setting"), ", ".join(extensions)))
        if _systemd_active("tlp.service") and _systemd_active("power-profiles-daemon.service"):
            checks.append(Check(WARN, _("TLP and power-profiles-daemon are both running"),
                                _("They override each other. Keep only one of them enabled.")))
        if not which("pkexec"):
            checks.append(Check(ERROR, _("pkexec is missing"), _("Install the pkexec / polkit package.")))
        if not os.path.exists(paths.HELPER):
            checks.append(Check(WARN, _("Helper not found"), paths.HELPER))
        if os.path.isdir("/sys/module/acpi_call"):
            checks.append(Check(INFO, _("acpi_call is loaded"),
                                _("It is not needed: everything here uses official kernel interfaces.")))
    return checks


def report_text() -> str:
    """Plain-text report suitable for bug reports."""
    dev = device_info()
    sysinfo = system_info()
    lines = [
        f"Laptux {__version__}  ({ISSUES})",
        f"Device: {dev.vendor} | {dev.product_version} | {dev.product_name} | BIOS {dev.bios_version} ({dev.bios_date})",
        f"OS: {sysinfo.os_name} | Kernel: {sysinfo.kernel} | Desktop: {sysinfo.desktop} ({sysinfo.session_type})",
        f"CPU: {sysinfo.cpu} | RAM: {sysinfo.memory_gib:.1f} GiB",
        "Modules: " + (", ".join(sysinfo.modules) or "-"),
        "",
        "Features:",
    ]
    for feature in registry.detect(experimental=True):
        try:
            value = feature.to_str(feature.get())
        except Exception as exc:  # noqa: BLE001
            value = f"error: {exc}"
        lines.append(f"  {feature.id} = {value}  [{feature.backend}]")
    lines += ["", "Checks:"]
    for check in run_checks():
        lines.append(f"  [{check.level}] {check.title}" + (f" — {check.detail}" if check.detail else ""))
    return "\n".join(lines)
