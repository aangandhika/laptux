"""Framework naming and diagnostics."""

from __future__ import annotations

from pathlib import Path

from ...backends.generic.power_supply import battery_dirs
from ...core import devices, sysfs
from ...core.device import PLACEHOLDERS
from ...core.doctor import INFO, WARN, Check, docs_url
from ...core.i18n import _
from ...core.model import END_THRESHOLD

DEVICES = devices.load(Path(__file__).with_name("devices.toml"))

MODULES = {
    "cros_ec_lpcs": "ChromeOS EC over LPC (the Framework embedded controller)",
    "cros_charge_control": "ChromeOS EC charge control (thresholds, charge behaviour)",
    "cros_ec_hwmon": "ChromeOS EC sensors (temperatures, fans)",
    "cros_kbd_led_backlight": "ChromeOS EC keyboard backlight",
}

DOCS = docs_url("vendors/framework.md")
EC_VERSION = "/sys/class/chromeos/cros_ec/version"


def describe_device(info) -> dict:
    """Framework puts the model in product_name: "Laptop (12th Gen Intel Core)", "Laptop 13 (AMD Ryzen 7040Series)"."""
    model = info.product_name.strip()
    if model.casefold() in PLACEHOLDERS:
        model = info.product_family.strip() or "Laptop"
    series = DEVICES.series_of(info)
    return {
        "model": model,
        "machine_type": "",
        "series": series.id if series else "framework",
        "display_name": model if model.casefold().startswith("framework") else f"Framework {model}",
    }


def ec_firmware() -> str:
    """The EC firmware that runs now (the RW copy, else the RO one)."""
    fields = {}
    for line in (sysfs.read(sysfs.path(EC_VERSION), "") or "").splitlines():
        key, sep, value = line.partition(":")
        if sep:
            fields[key.strip()] = value.strip()
    copy = fields.get("Firmware copy", "RW")
    return fields.get(f"{copy} version") or fields.get("RW version") or fields.get("RO version", "")


def checks(dev, system, detected) -> list[Check]:
    found = []
    if "cros_ec_lpcs" not in system.modules:
        found.append(Check(WARN, _("The {driver} driver is not loaded").format(driver="cros_ec_lpcs"),
                           _("Framework laptops reach their embedded controller through it: charge control, fan "
                             "readings and the keyboard backlight need it."), DOCS))
        return found
    version = ec_firmware()
    if version:
        found.append(Check(INFO, _("EC firmware {version}").format(version=version),
                           _("Reported by the ChromeOS EC driver.")))
    if END_THRESHOLD not in detected and battery_dirs():
        found.append(Check(INFO, _("The charge limit is kept by the Framework firmware"),
                           _("This embedded controller has Framework's own charge limit, so the kernel's standard "
                             "interface stays off. Set the limit in the BIOS setup or with framework_tool."), DOCS))
    return found
