"""ASUS naming and diagnostics."""

from __future__ import annotations

import re
from pathlib import Path

from ...core import devices
from ...core.device import PLACEHOLDERS
from ...core.doctor import WARN, Check, docs_url
from ...core.i18n import _

DEVICES = devices.load(Path(__file__).with_name("devices.toml"))

MODULES = {
    "asus_wmi": "ASUS WMI (charge limit, power modes, keyboard backlight)",
    "asus_nb_wmi": "ASUS notebook WMI (hotkeys and the laptop part of asus-wmi)",
    "asus_armoury": "ASUS Armoury firmware attributes (panel overdrive, GPU MUX, power limits; Linux 6.19+)",
}

DOCS = docs_url("vendors/asus.md")
GAMING = ("rog", "tuf")


def model_name(product_name: str, board_name: str) -> str:
    """ "ROG Zephyrus G14 GA403UV_GA403UV" -> "ROG Zephyrus G14 GA403UV",
    "Vivobook_ASUSLaptop X1502ZA_X1502ZA" -> "Vivobook X1502ZA"."""
    model = product_name.strip()
    board = board_name.strip()
    if board and model.casefold().endswith(f"_{board}".casefold()):
        model = model[: -len(board) - 1]
    model = re.sub(r"_ASUSLaptop\b", "", model, flags=re.IGNORECASE)
    return re.sub(r"[_\s]+", " ", model).strip()


def describe_device(info) -> dict:
    model = model_name(info.product_name, info.board_name)
    if model.casefold() in PLACEHOLDERS:
        model = info.product_family.strip() or "Laptop"
    board = info.board_name.strip()
    series = DEVICES.series_of(info)
    return {
        "model": model,
        "machine_type": board if board.casefold() not in PLACEHOLDERS else "",
        "series": series.id if series else "asus",
        "display_name": model if model.casefold().startswith("asus") else f"ASUS {model}",
    }


def checks(dev, system, detected) -> list[Check]:
    found: list[Check] = []
    if dev.series in GAMING and "asus_wmi" not in system.modules:
        found.append(Check(WARN, _("The {driver} driver is not loaded").format(driver="asus-wmi"),
                           _("The charge limit and power modes of ASUS laptops come from it."), DOCS))
    return found
