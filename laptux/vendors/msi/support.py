"""MSI naming and diagnostics: model name, board, product line and msi-ec checks (SPEC.md §11.3)."""

from __future__ import annotations

from pathlib import Path

from ...core import devices, registry, sysfs
from ...core.device import PLACEHOLDERS
from ...core.doctor import INFO, WARN, Check, docs_url
from ...core.features import EXPERIMENTAL
from ...core.i18n import _
from ...core.model import END_THRESHOLD
from .ec import SETTINGS, ec_attr, firmware_version, platform_device

DEVICES = devices.load(Path(__file__).with_name("devices.toml"))

MODULES = {
    "msi_ec": "MSI Embedded Controller (charge limits; more settings with the DKMS driver)",
    "msi_wmi_platform": "MSI WMI platform (fan speed sensors)",
}

DOCS = docs_url("vendors/msi.md")

#: MControlCenter (https://github.com/MControlSuite/MControlCenter) writes the same msi-ec attributes.
MCONTROLCENTER = ("/usr/bin/mcontrolcenter", "/usr/libexec/mcontrolcenter-helper",
                  "/usr/share/dbus-1/system-services/mcontrolcenter.helper.service")


def describe_device(info) -> dict:
    """MSI keeps the model in product_name ("Katana GF66 12UE") and the board in board_name ("MS-1583")."""
    model = info.product_name.strip()
    if model.casefold() in PLACEHOLDERS:
        model = info.board_name.strip()
    series = DEVICES.series_of(info)
    board = info.board_name.strip()
    return {
        "model": model,
        "machine_type": board if board.casefold() not in PLACEHOLDERS and board != model else "",
        "series": series.id if series else "msi",
        "display_name": model if model.casefold().startswith("msi") else f"MSI {model}",
    }


def mcontrolcenter_installed() -> bool:
    return any(sysfs.exists(sysfs.path(path)) for path in MCONTROLCENTER)


def checks(dev, system, detected) -> list[Check]:
    found = []
    version = firmware_version()
    if version:
        found.append(Check(INFO, _("EC firmware {version}").format(version=version),
                           _("Reported by the msi-ec driver.")))
    if not platform_device():
        if "msi_ec" not in system.modules:
            found.append(Check(WARN, _("The msi-ec driver is not loaded"),
                               _("Either it is not installed, or it does not support the EC firmware of this "
                                 "laptop. MSI charge limits need it."), DOCS))
        elif END_THRESHOLD in detected:
            found.append(Check(INFO, _("msi-ec from the official kernel: charge limits only"),
                               _("Power, fan and keyboard settings need the msi-ec DKMS driver and Experimental "
                                 "features in Settings."), DOCS))
    elif not any(ec_attr(name) for name in SETTINGS):
        found.append(Check(WARN, _("msi-ec does not support this EC firmware"),
                           _("The driver is loaded but offers no settings for this laptop."), DOCS))
    else:
        experimental = sorted(_(f.title) for f in detected.values() if f.tier == EXPERIMENTAL)
        if experimental and not registry.experimental():
            found.append(Check(INFO, _("More MSI settings are available"),
                               _("Turn on Experimental features in Settings to use: {names}.")
                               .format(names=", ".join(experimental)), DOCS))
        elif experimental:
            found.append(Check(INFO, _("The msi-ec DKMS driver is in use"),
                               _("Its settings are experimental: {names}.").format(names=", ".join(experimental))))
    if mcontrolcenter_installed():
        found.append(Check(WARN, _("MControlCenter is installed"),
                           _("It changes the same msi-ec settings as Laptux. Use one app at a time, or they will "
                             "undo each other's changes.")))
    return found
