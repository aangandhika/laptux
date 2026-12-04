"""Gigabyte naming and diagnostics."""

from __future__ import annotations

from pathlib import Path

from ...core import devices, registry
from ...core.device import PLACEHOLDERS
from ...core.doctor import INFO, Check, docs_url
from ...core.features import EXPERIMENTAL
from ...core.i18n import _

DEVICES = devices.load(Path(__file__).with_name("devices.toml"))

MODULES = {
    "aorus_laptop": "gigabyte-laptop-wmi (out of tree: charge limit, fan modes and sensors of AERO and AORUS laptops)",
    "gigabyte_laptop": "gigabyte-laptop-wmi before September 2024 (out of tree)",
}

DOCS = docs_url("vendors/gigabyte.md")
LINES = ("aero", "aorus", "gaming")


def describe_device(info) -> dict:
    """Gigabyte puts the model in product_name ("AORUS 16X ASG") and the line in product_family ("AORUS")."""
    model = info.product_name.strip()
    if model.casefold() in PLACEHOLDERS:
        model = info.product_family.strip() or "Laptop"
    series = DEVICES.series_of(info)
    branded = model.casefold().startswith(("aorus", "aero", "gigabyte"))
    return {
        "model": model,
        "machine_type": "",
        "series": series.id if series else "gigabyte",
        "display_name": model if branded else f"Gigabyte {model}",
    }


def module_loaded(system) -> bool:
    return "aorus_laptop" in system.modules or "gigabyte_laptop" in system.modules


def checks(dev, system, detected) -> list[Check]:
    found: list[Check] = []
    if module_loaded(system):
        experimental = sorted(_(f.title) for f in detected.values() if f.tier == EXPERIMENTAL)
        if experimental and not registry.experimental():
            found.append(Check(INFO, _("More Gigabyte settings are available"),
                               _("gigabyte-laptop-wmi is loaded. Turn on Experimental features in Settings to use: "
                                 "{names}.").format(names=", ".join(experimental)), DOCS))
        elif experimental:
            found.append(Check(INFO, _("gigabyte-laptop-wmi is in use"),
                               _("It is not part of the official kernel. Its settings are experimental: {names}.")
                               .format(names=", ".join(experimental))))
    elif dev.series in LINES:
        found.append(Check(INFO, _("gigabyte-laptop-wmi adds more settings"),
                           _("AERO and AORUS laptops have no driver in the official kernel. The out-of-tree module "
                             "gigabyte-laptop-wmi adds a charge limit and fan modes, which Laptux offers as "
                             "experimental settings."), DOCS))
    return found
