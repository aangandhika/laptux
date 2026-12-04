"""Framework plugin: Framework Laptop 12, 13 and 16 with their ChromeOS-style embedded controller.

Everything Laptux changes on a Framework uses standard interfaces that the generic backends handle:
the battery's thresholds and `charge_behaviour` (`cros_charge-control`), the keyboard backlight
LED `chromeos::kbd_backlight` and the `cros_ec` hwmon sensors. This plugin names the laptop, shows
the EC firmware version and explains when the firmware keeps the charge limit to itself.
See docs/vendors/framework.md.
"""

from __future__ import annotations

from ...core.manifest import WriteRule
from ...core.plugins import Vendor
from .support import DEVICES, MODULES, checks, describe_device

VENDOR = Vendor(
    id="framework",
    name="Framework",
    sys_vendors=("Framework",),
    modules=("cros_ec_lpcs", "cros_charge_control", "cros_ec_hwmon", "cros_kbd_led_backlight"),
    min_kernel="6.11",
)

__all__ = ["BACKENDS", "CAPTURE", "DEVICES", "MODULES", "VENDOR", "WRITE_MANIFEST", "checks", "describe_device"]

BACKENDS: dict[str, list] = {}

WRITE_MANIFEST: tuple[WriteRule, ...] = ()

#: Extra files for `laptux report --capture`: the EC's firmware versions.
CAPTURE: tuple[str, ...] = ("/sys/class/chromeos/cros_ec/version",)
