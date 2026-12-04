"""MSI plugin: the msi-ec driver (SPEC.md §11.3).

* Charge limit (stable): `charge_control_*_threshold` in power_supply, from the msi-ec driver of the
  official kernel (Linux 6.4 and newer) or from the DKMS driver. The generic battery backends handle
  it. The embedded controller keeps one value: the start threshold is always 10% below the stop
  threshold, so only the stop threshold is offered.
* Power mode, fan mode, Cooler Boost, camera and Fn/Windows key position (experimental): attributes of
  the out-of-tree msi-ec DKMS driver under /sys/devices/platform/msi-ec/ (`ec.py`).
* Keyboard backlight: the DKMS driver's `msiacpi::kbd_backlight` LED, a standard interface that the
  generic backends handle.

msi-ec recognises laptops by the firmware version of the embedded controller, not by DMI, so
Laptux never assumes a feature from the model name: every backend checks its own attribute.
"""

from __future__ import annotations

from ...core.i18n import N_
from ...core.manifest import BOOL, ENUM, WriteRule
from ...core.model import END_THRESHOLD, START_THRESHOLD
from ...core.plugins import Vendor
from .ec import MSI_EC, CoolerBoost, FanMode, FnKeyPosition, ShiftMode, Webcam
from .support import DEVICES, MODULES, checks, describe_device

VENDOR = Vendor(
    id="msi",
    name="MSI",
    # The DMI vendors that the kernel's msi-ec driver matches.
    sys_vendors=("Micro-Star International", "MICRO-STAR INT"),
    modules=("msi_ec",),
    min_kernel="6.4",
)

__all__ = ["BACKENDS", "CAPTURE", "DEVICES", "DISABLE", "LABELS", "MODULES", "VENDOR", "WRITE_MANIFEST", "checks",
           "describe_device"]

BACKENDS: dict[str, list] = {
    "power.profile": [ShiftMode],
    "fan.mode": [FanMode],
    "fan.boost": [CoolerBoost],
    "camera.power": [Webcam],
    "keyboard.fn_win_swap": [FnKeyPosition],
}

# The firmware derives the start threshold from the stop threshold (stop - 10).
DISABLE: tuple[str, ...] = (START_THRESHOLD,)

LABELS: dict[str, dict] = {
    END_THRESHOLD: {"subtitle": N_("Percent. MSI firmware starts charging again 10% below this limit.")},
}

#: Extra files for `laptux report --capture` (the report never reads the debug/ attributes).
CAPTURE: tuple[str, ...] = (MSI_EC + "/*", MSI_EC + "/*/*")

WRITE_MANIFEST: tuple[WriteRule, ...] = (
    WriteRule("power.profile", (MSI_EC + "/shift_mode",), ENUM),
    WriteRule("fan.mode", (MSI_EC + "/fan_mode",), ENUM),
    WriteRule("fan.boost", (MSI_EC + "/cooler_boost",), BOOL),
    WriteRule("camera.power", (MSI_EC + "/webcam",), BOOL),
    WriteRule("keyboard.fn_win_swap", (MSI_EC + "/fn_key",), ENUM),
)
