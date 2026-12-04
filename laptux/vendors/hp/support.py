"""HP naming and diagnostics."""

from __future__ import annotations

from pathlib import Path

from ...core import devices
from ...core.device import PLACEHOLDERS
from ...core.doctor import WARN, Check, docs_url
from ...core.i18n import _

DEVICES = devices.load(Path(__file__).with_name("devices.toml"))

MODULES = {"hp_wmi": "HP WMI (power modes and fans of OMEN and Victus laptops)"}

DOCS = docs_url("vendors/hp.md")
GAMING = ("omen", "victus")


def describe_device(info) -> dict:
    """HP puts the model in product_name ("Victus by HP Laptop 16-d1xxx") and the board ID in board_name ("8A26")."""
    model = info.product_name.strip()
    if model.casefold() in PLACEHOLDERS:
        model = info.product_family.strip() or "Laptop"
    board = info.board_name.strip()
    series = DEVICES.series_of(info)
    branded = model.casefold().startswith("hp") or " by hp" in model.casefold()
    return {
        "model": model,
        "machine_type": board if board.casefold() not in PLACEHOLDERS else "",
        "series": series.id if series else "hp",
        "display_name": model if branded else f"HP {model}",
    }


def checks(dev, system, detected) -> list[Check]:
    found = []
    if dev.series in GAMING and "hp_wmi" not in system.modules:
        found.append(Check(WARN, _("The {driver} driver is not loaded").format(driver="hp-wmi"),
                           _("Power modes and fan readings of OMEN and Victus laptops come from it."), DOCS))
    return found
