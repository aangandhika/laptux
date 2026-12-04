"""Acer naming and diagnostics."""

from __future__ import annotations

from pathlib import Path

from ...core import devices, registry, sysfs
from ...core.device import PLACEHOLDERS
from ...core.doctor import INFO, WARN, Check, docs_url
from ...core.features import EXPERIMENTAL
from ...core.i18n import _

DEVICES = devices.load(Path(__file__).with_name("devices.toml"))

MODULES = {
    "acer_wmi": "Acer WMI (power modes, sensors and fan control of Predator and Nitro laptops)",
    "acer_wmi_battery": "Acer battery health mode (80% charge limit)",
    "linuwu_sense": "Linuwu-Sense (out-of-tree replacement for acer-wmi with PredatorSense features)",
}

DOCS = docs_url("vendors/acer.md")
GAMING = ("predator", "nitro")
PROFILE_NAMES = "/sys/class/platform-profile/platform-profile-*/name"


def describe_device(info) -> dict:
    """Acer puts the model in product_name: "Predator PH16-71", "Nitro AN515-58", "Swift SF314-34"."""
    model = info.product_name.strip()
    if model.casefold() in PLACEHOLDERS:
        model = info.product_family.strip() or "Laptop"
    series = DEVICES.series_of(info)
    return {
        "model": model,
        "machine_type": "",
        "series": series.id if series else "acer",
        "display_name": model if model.casefold().startswith("acer") else f"Acer {model}",
    }


def acer_power_modes() -> bool:
    """Did acer-wmi (or Linuwu-Sense, which keeps its name) register the power mode handler `acer-wmi`?"""
    return any(sysfs.read(path) == "acer-wmi" for path in sysfs.glob(PROFILE_NAMES))


def checks(dev, system, detected) -> list[Check]:
    found: list[Check] = []
    if "linuwu_sense" in system.modules:
        experimental = sorted(_(f.title) for f in detected.values() if f.tier == EXPERIMENTAL)
        if experimental and not registry.experimental():
            found.append(Check(INFO, _("More Acer settings are available"),
                               _("Linuwu-Sense is loaded. Turn on Experimental features in Settings to use: {names}.")
                               .format(names=", ".join(experimental)), DOCS))
        elif experimental:
            found.append(Check(INFO, _("Linuwu-Sense is in use"),
                               _("It replaces acer-wmi. Its settings are experimental: {names}.")
                               .format(names=", ".join(experimental))))
    if dev.series not in GAMING:
        return found
    if "acer_wmi" not in system.modules and "linuwu_sense" not in system.modules:
        found.append(Check(WARN, _("The {driver} driver is not loaded").format(driver="acer-wmi"),
                           _("Power modes, fan readings and fan control of Predator and Nitro laptops come from it."),
                           DOCS))
    elif not acer_power_modes():
        found.append(Check(INFO, _("No power modes from acer-wmi"),
                           _("The driver offers them only on the models it lists, and a newer kernel may add yours. "
                             "The Acer page of the documentation explains the module option predator_v4.")))
    return found
