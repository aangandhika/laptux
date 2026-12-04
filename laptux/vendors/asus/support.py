"""ASUS naming and diagnostics."""

from __future__ import annotations

import re
from pathlib import Path

from ...core import devices
from ...core.device import PLACEHOLDERS
from ...core.doctor import INFO, WARN, Check, docs_url
from ...core.i18n import _
from . import dbus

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
    asusd = dbus.get_property(dbus.ASUSD, "Version") is not None
    if asusd:
        found.append(Check(INFO, _("Some ASUS settings stay with asusctl"),
                           _("Laptux changes the charge limit, the power mode and the fan curves through asusd. "
                             "Keyboard lighting, panel overdrive, power limits and the AniMe display stay with asusctl "
                             "and ROG Control Center.")))
    elif dev.series in GAMING and not dbus.owns(dbus.ASUSD):
        found.append(Check(INFO, _("asusctl offers more ASUS settings"),
                           _("Keyboard lighting, panel overdrive and power limits of ROG and TUF laptops are in "
                             "asusctl (asus-linux.org). When it runs, Laptux changes its settings through it.")))
    if dbus.owns(dbus.ASUSD) and not asusd:
        found.append(Check(WARN, _("Laptux cannot reach {daemon}").format(daemon="asusd"),
                           _("asusd manages the charge limit, the power mode and the fan curves, so Laptux leaves them "
                             "alone. Laptux needs asusctl 6.1 or newer, and your user in one of the groups adm, sudo, "
                             "users or wheel."), DOCS))
    if dbus.owns(dbus.SUPERGFXD) and dbus.call(dbus.SUPERGFXD, "Version") is None:
        found.append(Check(WARN, _("Laptux cannot reach {daemon}").format(daemon="supergfxd"),
                           _("supergfxd switches the GPU mode, so Laptux leaves it alone. Your user must be in one of "
                             "the groups adm, sudo, users or wheel."), DOCS))
    return found
