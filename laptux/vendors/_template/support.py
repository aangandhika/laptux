"""Naming and diagnostics of the template plugin."""

from __future__ import annotations

from pathlib import Path

from ...core import devices
from ...core.device import PLACEHOLDERS
from ...core.doctor import WARN, Check, docs_url
from ...core.i18n import _

DEVICES = devices.load(Path(__file__).with_name("devices.toml"))

#: Kernel modules worth listing in `laptux report`, with a short description.
MODULES = {"example_laptop": "Example laptop driver"}


def describe_device(info) -> dict:
    """How this brand names its laptops in DMI. Look at a few real `laptux report` outputs first."""
    model = info.product_name.strip()
    if model.casefold() in PLACEHOLDERS:
        model = info.product_version.strip()
    series = DEVICES.series_of(info)
    return {
        "model": model,
        "machine_type": info.board_name.strip(),
        "series": series.id if series else "example",
        "display_name": model if model.casefold().startswith("example") else f"Example {model}",
    }


def checks(dev, system, detected) -> list[Check]:
    """Hints for `laptux doctor` and the Diagnostics page. A check with a url also shows on the dashboard."""
    found = []
    if "example_laptop" not in system.modules:
        found.append(Check(WARN, _("The {driver} driver is not loaded").format(driver="example_laptop"),
                           _("Try: sudo modprobe {driver}").format(driver="example_laptop"),
                           docs_url("vendors/_template.md")))
    return found
