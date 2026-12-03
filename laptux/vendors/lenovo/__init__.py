"""Lenovo plugin: IdeaPad, Legion, LOQ, Yoga, ThinkBook (`ideapad_laptop`) and ThinkPad (`thinkpad_acpi`).

ThinkPad thresholds, charge behaviour and power modes, and the extra Legion power modes of
`lenovo-wmi-gamezone`, use standard interfaces and come from the generic backends.
"""

from __future__ import annotations

from ...core.manifest import BOOL, ENUM, WriteRule
from ...core.plugins import Vendor
from .ideapad import AlwaysOnUsb, CameraPower, FanMode, FnLock, IdeapadConservationLegacy, TouchpadEC

VENDOR = Vendor(
    id="lenovo",
    name="Lenovo",
    sys_vendors=("LENOVO",),
    modules=("ideapad_laptop", "thinkpad_acpi", "lenovo_wmi_gamezone"),
)

BACKENDS: dict[str, list] = {
    "battery.charge_mode": [IdeapadConservationLegacy],
    "keyboard.fn_lock": [FnLock],
    "input.touchpad": [TouchpadEC],
    "usb.always_on": [AlwaysOnUsb],
    "camera.power": [CameraPower],
    "fan.mode": [FanMode],
}

VPC = "/sys/bus/platform/devices/VPC2004:*/"

WRITE_MANIFEST: tuple[WriteRule, ...] = (
    WriteRule("battery.charge_mode", (VPC + "conservation_mode",), ENUM),
    WriteRule("keyboard.fn_lock", (VPC + "fn_lock",), BOOL),
    WriteRule("input.touchpad", (VPC + "touchpad",), BOOL),
    WriteRule("usb.always_on", (VPC + "usb_charging",), BOOL),
    WriteRule("camera.power", (VPC + "camera_power",), BOOL),
    WriteRule("fan.mode", (VPC + "fan_mode",), ENUM),
)
