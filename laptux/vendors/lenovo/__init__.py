"""Lenovo plugin: IdeaPad, Legion, LOQ, Yoga, ThinkBook (`ideapad_laptop`) and ThinkPad (`thinkpad_acpi`).

ThinkPad thresholds, charge behaviour and power modes, and the extra Legion power modes of
`lenovo-wmi-gamezone`, use standard interfaces and come from the generic backends.
"""

from __future__ import annotations

from ...core.i18n import N_
from ...core.manifest import BOOL, ENUM, WriteRule
from ...core.plugins import Vendor
from .ideapad import AlwaysOnUsb, CameraPower, FanMode, FnLock, IdeapadConservationLegacy, TouchpadEC
from .support import DEVICES, MODULES, checks, describe_device

VENDOR = Vendor(
    id="lenovo",
    name="Lenovo",
    sys_vendors=("LENOVO",),
    modules=("ideapad_laptop", "thinkpad_acpi", "lenovo_wmi_gamezone"),
)

__all__ = ["BACKENDS", "CAPTURE", "DEVICES", "LABELS", "MODULES", "VENDOR", "WRITE_MANIFEST", "checks",
           "describe_device"]

BACKENDS: dict[str, list] = {
    "battery.charge_mode": [IdeapadConservationLegacy],
    "keyboard.fn_lock": [FnLock],
    "input.touchpad": [TouchpadEC],
    "usb.always_on": [AlwaysOnUsb],
    "camera.power": [CameraPower],
    "fan.mode": [FanMode],
}

# Lenovo's own wording (SPEC.md §9), as in Lenovo Vantage.
LABELS: dict[str, dict] = {
    "battery.charge_mode": {"choices": {
        "conservation": (
            N_("Conservation mode"),
            N_("Stops charging at about 60–80% (depends on the model) while plugged in. "
               "The laptop then runs straight from the adapter and the battery only rests. "
               "Best if you keep the charger connected all day."),
        ),
        "rapid": (N_("Rapid Charge"), N_("Charges faster with higher power. More heat; use it only when you need it.")),
    }},
    "power.profile": {"subtitle": N_("Also switchable with Fn+Q on many IdeaPad, Legion and LOQ models.")},
    "keyboard.backlight": {"subtitle": N_("Fn+Space changes it from the keyboard.")},
}

VPC = "/sys/bus/platform/devices/VPC2004:*/"

#: Extra files for `laptux report --capture`.
CAPTURE: tuple[str, ...] = (VPC + "*",)

WRITE_MANIFEST: tuple[WriteRule, ...] = (
    WriteRule("battery.charge_mode", (VPC + "conservation_mode",), ENUM),
    WriteRule("keyboard.fn_lock", (VPC + "fn_lock",), BOOL),
    WriteRule("input.touchpad", (VPC + "touchpad",), BOOL),
    WriteRule("usb.always_on", (VPC + "usb_charging",), BOOL),
    WriteRule("camera.power", (VPC + "camera_power",), BOOL),
    WriteRule("fan.mode", (VPC + "fan_mode",), ENUM),
)
