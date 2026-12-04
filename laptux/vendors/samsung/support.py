"""Samsung naming and diagnostics."""

from __future__ import annotations

from pathlib import Path

from ...core import devices
from ...core.device import PLACEHOLDERS
from ...core.doctor import WARN, Check, docs_url
from ...core.i18n import _

DEVICES = devices.load(Path(__file__).with_name("devices.toml"))

MODULES = {"samsung_galaxybook": "Samsung Galaxy Book (power modes, charge limit, firmware settings)"}

DOCS = docs_url("vendors/samsung.md")


def describe_device(info) -> dict:
    """Galaxy Books keep the model in product_family ("Galaxy Book4 Ultra") and its code in product_name ("960XGL")."""
    family, code = info.product_family.strip(), info.product_name.strip()
    model = family if "galaxy" in family.casefold() else code
    if model.casefold() in PLACEHOLDERS:
        model = code
    series = DEVICES.series_of(info)
    return {
        "model": model,
        "machine_type": code if code != model and code.casefold() not in PLACEHOLDERS else "",
        "series": series.id if series else "samsung",
        "display_name": model if model.casefold().startswith("samsung") else f"Samsung {model}",
    }


def checks(dev, system, detected) -> list[Check]:
    found = []
    if dev.series == "galaxybook" and "samsung_galaxybook" not in system.modules:
        found.append(Check(WARN, _("The {driver} driver is not loaded").format(driver="samsung-galaxybook"),
                           _("It needs Linux 6.15 or newer. Power modes, the charge limit and the keyboard "
                             "backlight of Galaxy Books come from it."), DOCS))
    return found
