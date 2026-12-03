"""Lenovo plugin: IdeaPad, Legion, LOQ, Yoga, ThinkBook (`ideapad_laptop`) and ThinkPad (`thinkpad_acpi`).

ThinkPad thresholds, charge behaviour and power modes, and the extra Legion power modes of
`lenovo-wmi-gamezone`, use standard interfaces and come from the generic backends.
"""

from __future__ import annotations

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
