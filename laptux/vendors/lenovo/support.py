"""Lenovo naming and diagnostics: model name, machine type, product line and Lenovo-specific checks."""

from __future__ import annotations

from pathlib import Path

from ...backends.generic.power_supply import battery_dirs
from ...core import devices
from ...core.device import PLACEHOLDERS
from ...core.doctor import ERROR, INFO, Check
from ...core.i18n import _
from ...core.model import END_THRESHOLD

DEVICES = devices.load(Path(__file__).with_name("devices.toml"))

MODULES = {
    "ideapad_laptop": "IdeaPad / Legion / Yoga / LOQ / ThinkBook ACPI driver",
    "thinkpad_acpi": "ThinkPad ACPI driver",
    "legion_laptop": "LenovoLegionLinux (out-of-tree)",
    "lenovo_wmi_gamezone": "Lenovo WMI Gamezone (power modes)",
    "lenovo_wmi_other": "Lenovo WMI Other (power limits)",
    "lenovo_ymc": "Lenovo Yoga mode control",
}

IDEAPAD_FAMILY = ("ideapad", "legion", "loq", "yoga", "thinkbook", "lenovo")


def describe_device(info) -> dict:
    """Lenovo keeps the marketing name in product_version and the machine type in product_name."""
    model = next((value.strip() for value in (info.product_version, info.product_family)
                  if value.strip().lower() not in PLACEHOLDERS | {"lenovo"}), "") or info.product_name.strip()
    series = DEVICES.series_of(info)
    return {
        "model": model,
        "machine_type": info.product_name.strip(),
        "series": series.id if series else "lenovo",
        "display_name": model if model.lower().startswith("lenovo") else f"Lenovo {model}",
    }


def checks(dev, system, detected) -> list[Check]:
    found = []
    charge = detected.get("battery.charge_mode")
    if charge is not None:
        if "rapid" not in [c.value for c in charge.choices()]:
            if system.kernel_version < (6, 19):
                found.append(Check(INFO, _("Rapid Charge needs Linux 6.19 or newer")))
            else:
                found.append(Check(INFO, _("This model does not report Rapid Charge support")))
        if getattr(charge, "legacy_interface", False):
            found.append(Check(INFO, _("Using the legacy conservation_mode interface"),
                               _("Linux 6.17 and newer use the standard charge_types interface instead.")))
    elif END_THRESHOLD not in detected and battery_dirs():
        if dev.series in IDEAPAD_FAMILY:
            if "ideapad_laptop" not in system.modules:
                found.append(Check(ERROR, _("The ideapad_laptop driver is not loaded"),
                                   _("Try: sudo modprobe ideapad_laptop")))
            else:
                found.append(Check(INFO, _("Your firmware may not offer Conservation mode to Linux.")))
        elif dev.series == "thinkpad" and "thinkpad_acpi" not in system.modules:
            found.append(Check(ERROR, _("The thinkpad_acpi driver is not loaded"),
                               _("Try: sudo modprobe thinkpad_acpi")))
    if "legion_laptop" not in system.modules and dev.series in ("legion", "loq"):
        found.append(Check(INFO, _("Custom fan curves are not managed here"),
                           _("For fan curves on Legion/LOQ see the LenovoLegionLinux project.")))
    return found
