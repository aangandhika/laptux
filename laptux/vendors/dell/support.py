"""Dell naming and diagnostics."""

from __future__ import annotations

from pathlib import Path

from ...core import devices, sysfs
from ...core.device import PLACEHOLDERS
from ...core.doctor import INFO, WARN, Check, docs_url
from ...core.i18n import _

DEVICES = devices.load(Path(__file__).with_name("devices.toml"))

MODULES = {
    "alienware_wmi": "Alienware WMI (power modes, fans and fan boost of Alienware and Dell G laptops)",
    "dell_laptop": "Dell laptop extras (battery charging modes and thresholds, keyboard backlight)",
}

DOCS = docs_url("vendors/dell.md")
GAMING = ("alienware", "dell-g")
PROFILE_NAMES = "/sys/class/platform-profile/platform-profile-*/name"
HWMON_NAMES = "/sys/class/hwmon/hwmon*/name"


def awcc_found() -> bool:
    """Did alienware-wmi register its power modes (handler `alienware-wmi`) or its hwmon device (`alienware_wmi`)?"""
    names = {sysfs.read(path) for path in sysfs.glob(PROFILE_NAMES)}
    names |= {sysfs.read(path) for path in sysfs.glob(HWMON_NAMES)}
    return bool(names & {"alienware-wmi", "alienware_wmi"})


def describe_device(info) -> dict:
    """Alienware: "Alienware m16 R1". Dell G: "Dell G15 5530", or "G3 3590" without the brand."""
    model = info.product_name.strip()
    if model.casefold() in PLACEHOLDERS:
        model = info.product_family.strip() or "Laptop"
    series = DEVICES.series_of(info)
    alienware = info.vendor.strip().casefold().startswith("alienware")
    branded = model.casefold().startswith(("dell", "alienware"))
    return {
        "model": model,
        "machine_type": "",
        "series": series.id if series else "alienware" if alienware else "dell",
        "display_name": model if branded else f"{'Alienware' if alienware else 'Dell'} {model}",
    }


def checks(dev, system, detected) -> list[Check]:
    found: list[Check] = []
    if dev.series not in GAMING:
        return found
    if "alienware_wmi" not in system.modules:
        found.append(Check(WARN, _("The {driver} driver is not loaded").format(driver="alienware-wmi"),
                           _("Power modes, fan readings and fan boost of Alienware and Dell G laptops come from "
                             "it."), DOCS))
    elif not awcc_found():
        found.append(Check(INFO, _("No power modes or fan boost from alienware-wmi"),
                           _("The driver offers them only on the models it lists. Kernels before 6.18 list single "
                             "models; newer ones match whole product lines: Alienware m, x, Aurora and Area-51, and "
                             "Dell G15, G16, G3 and G5.")))
    return found
