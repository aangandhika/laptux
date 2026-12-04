"""Huawei and HONOR naming and diagnostics."""

from __future__ import annotations

from pathlib import Path

from ...backends.generic.power_supply import battery_dirs
from ...core import devices
from ...core.device import PLACEHOLDERS
from ...core.doctor import INFO, WARN, Check, docs_url
from ...core.i18n import _
from ...core.model import END_THRESHOLD
from .backends import platform_attr

DEVICES = devices.load(Path(__file__).with_name("devices.toml"))

MODULES = {"huawei_wmi": "Huawei WMI (charge thresholds, Fn Lock; also HONOR laptops)"}

DOCS = docs_url("vendors/huawei.md")
MODEL_WORDS = ("matebook", "magicbook")


def describe_device(info) -> dict:
    """The model is either in product_name ("HUAWEI MateBook X") or only in product_family ("HONOR MagicBook",
    with a model code such as "GOH-X" in product_name)."""
    name, family = info.product_name.strip(), info.product_family.strip()
    brand = "HONOR" if info.vendor.strip().casefold().startswith("honor") else "Huawei"
    if any(word in name.casefold() for word in MODEL_WORDS) or not family or family.casefold() in PLACEHOLDERS:
        model, code = name, ""
    else:
        model, code = family, name
    series = DEVICES.series_of(info)
    display = model if model.casefold().startswith(("huawei", "honor")) else f"{brand} {model}"
    return {
        "model": model,
        "machine_type": code if code.casefold() not in PLACEHOLDERS else "",
        "series": series.id if series else "huawei",
        "display_name": display,
    }


def checks(dev, system, detected) -> list[Check]:
    found = []
    if "huawei_wmi" not in system.modules:
        found.append(Check(WARN, _("The {driver} driver is not loaded").format(driver="huawei-wmi"),
                           _("Charge thresholds and Fn Lock come from it (Linux 5.5 and newer)."), DOCS))
        return found
    if END_THRESHOLD not in detected and battery_dirs():
        found.append(Check(INFO, _("This model does not offer charge thresholds to Linux"),
                           _("The huawei-wmi driver is loaded, but the firmware did not answer its threshold query.")))
    if platform_attr("fn_lock_state") is None and system.kernel_version < (7, 3):
        found.append(Check(INFO, _("Fn Lock on newer models needs Linux 7.3 or newer"),
                           _("Models such as the MateBook 14 2024 switch Fn Lock through new ACPI methods."), DOCS))
    return found
