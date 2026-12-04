"""Diagnostics: what is supported, what is missing, and what may conflict."""

from __future__ import annotations

import os
from dataclasses import dataclass

from .. import DOCS
from ..backends.generic.power_supply import battery_dirs
from . import conflicts, paths, plugins, registry, sysfs
from .commands import which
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


CONFLICTS_URL = "vendors/generic.md#conflicts-with-other-tools"


def conflict_checks(found: list[conflicts.Conflict]) -> list[Check]:
    return [Check(c.level, c.title, c.detail, docs_url(CONFLICTS_URL) if c.level == WARN else "") for c in found]


def notices() -> list[Check]:
    """Checks worth a card on the dashboard: vendor problems, anything the user should read about, and
    other tools that change the same settings.

    Cheap enough for the GUI start-up: two systemctl calls, no D-Bus queries.
    """
    dev = device_info()
    detected = {f.id: f for f in registry.detect(experimental=True)}
    found = [check for check in vendor_checks(dev, system_info(), detected) if check.level in (WARN, ERROR) or check.url]
    return found + [c for c in conflict_checks(conflicts.find(detected, slow=False)) if c.level == WARN]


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

    checks.extend(conflict_checks(conflicts.find(detected)))

    if not sysfs.is_fake():
        if not which("pkexec"):
            checks.append(Check(ERROR, _("pkexec is missing"), _("Install the pkexec / polkit package.")))
        if not os.path.exists(paths.HELPER):
            checks.append(Check(WARN, _("Helper not found"), paths.HELPER))
        if os.path.isdir("/sys/module/acpi_call"):
            checks.append(Check(INFO, _("acpi_call is loaded"),
                                _("It is not needed: everything here uses official kernel interfaces.")))
    return checks
