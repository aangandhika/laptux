"""Diagnostics: what is supported, what is missing, and what may conflict."""

from __future__ import annotations

import glob
import os
import re
from dataclasses import dataclass

from .. import DOCS
from ..backends.generic.power_supply import battery_dirs
from . import paths, plugins, registry, sysfs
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
    #: Where to read more. Vendor checks with a link also show on the dashboard (`notices`).
    url: str = ""


def docs_url(page: str) -> str:
    """The web address of a page in docs/, for example docs_url("vendors/msi.md")."""
    return f"{DOCS}/{page}"


def vendor_checks(dev, sysinfo, detected: dict) -> list[Check]:
    """What the matching vendor plugins know: their own checks, then notes about this model (devices.toml)."""
    found: list[Check] = []
    for plugin in plugins.matching(dev.vendor):
        plugin_checks = getattr(plugin, "checks", None)
        if plugin_checks is not None:
            found.extend(plugin_checks(dev, sysinfo, detected))
        data = getattr(plugin, "DEVICES", None)
        for device in data.devices_for(dev) if data is not None else []:
            for note in device.notes:
                found.append(Check(INFO, _("About the {model}").format(model=device.name), _(note)))
    return found


def notices() -> list[Check]:
    """Vendor checks worth a card on the dashboard: problems, and anything the user should read about.

    Cheap enough for the GUI start-up: no external tools run.
    """
    dev = device_info()
    detected = {f.id: f for f in registry.detect(experimental=True)}
    return [check for check in vendor_checks(dev, system_info(), detected) if check.level in (WARN, ERROR) or check.url]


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

    vendors = plugins.matching(dev.vendor)
    if vendors:
        names = ", ".join(plugin.VENDOR.name for plugin in vendors)
        detail = dev.display_name + (f" ({dev.machine_type})" if dev.machine_type else "")
        checks.append(Check(OK, _("Vendor support: {name}").format(name=names), detail))
    else:
        checks.append(Check(INFO, _("No vendor plugin for this laptop"),
                            _("Standard Linux interfaces are used where available.")))

    checks.append(Check(INFO, _("Kernel {version}").format(version=sysinfo.kernel)))

    charge = detected.get("battery.charge_mode")
    if charge is not None:
        checks.append(Check(OK, _("Battery charging mode is supported"), charge.backend))
    elif END_THRESHOLD in detected:
        checks.append(Check(OK, _("Battery charge thresholds are supported"), detected[END_THRESHOLD].backend))
    elif battery_dirs():
        checks.append(Check(WARN, _("No battery charge control found")))
    else:
        checks.append(Check(INFO, _("No battery found")))

    if "power.profile" in detected:
        checks.append(Check(OK, _("Power modes are supported"), detected["power.profile"].backend))
    else:
        checks.append(Check(INFO, _("No power mode interface found"),
                            _("Install power-profiles-daemon or check the platform_profile driver.")))

    checks.extend(vendor_checks(dev, sysinfo, detected))

    if not sysfs.is_fake():
        tlp_hits = _tlp_charge_settings()
        if tlp_hits and _systemd_active("tlp.service"):
            checks.append(Check(WARN, _("TLP also controls battery charging"),
                                _("Remove these TLP settings or let only one tool manage charging: {lines}")
                                .format(lines="; ".join(tlp_hits))))
        if _upower_threshold_enabled():
            checks.append(Check(INFO, _("GNOME “Preserve Battery Health” is on"),
                                _("UPower applies it at startup. That is fine with a charge limit, but if you want "
                                  "full or fast charging here, turn it off in Settings → Power.")))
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
