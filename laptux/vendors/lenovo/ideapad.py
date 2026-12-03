"""Lenovo IdeaPad, Legion, LOQ, Yoga and ThinkBook settings of `ideapad_laptop` (VPC2004 device)."""

from __future__ import annotations

import os

from ...backends.generic.battery import ChargeModeBase, ChargeTypes, charge_mode_choice
from ...backends.generic.devices import TouchpadBase
from ...core import sysfs
from ...core.features import CHOICE, Choice, Feature, SysfsToggle
from ...core.i18n import N_

VPC = "/sys/bus/platform/devices/VPC2004:*"


def ideapad_attr(name: str) -> str | None:
    for directory in sysfs.glob(VPC):
        candidate = os.path.join(directory, name)
        if os.path.exists(candidate):
            return candidate
    return None


class IdeapadConservationLegacy(ChargeModeBase):
    """Kernels before 6.17 only expose this boolean, without Rapid Charge.

    Newer kernels offer the same switch through the standard `charge_types`, so this backend steps
    aside when the generic one is available, even though vendor backends are tried first.
    """

    backend = "ideapad_laptop: conservation_mode"
    legacy_interface = True

    def available(self) -> bool:
        return ideapad_attr("conservation_mode") is not None and not ChargeTypes().available()

    def get(self):
        value = sysfs.read_int(ideapad_attr("conservation_mode"))
        if value is None:
            return None
        return "conservation" if value == 1 else "standard"

    def choices(self) -> list[Choice]:
        return [charge_mode_choice("standard"), charge_mode_choice("conservation")]

    def set(self, value) -> None:
        sysfs.write(ideapad_attr("conservation_mode"), "1" if value == "conservation" else "0")


class FnLock(SysfsToggle):
    id = "keyboard.fn_lock"
    category = "input"
    title = N_("Fn Lock")
    subtitle = N_("Same as Fn+Esc: swaps the F1–F12 row between hotkeys and standard function keys.")
    backend = "ideapad_laptop: fn_lock"

    def attr(self):
        return ideapad_attr("fn_lock")


class AlwaysOnUsb(SysfsToggle):
    id = "usb.always_on"
    category = "device"
    title = N_("Always-on USB")
    subtitle = N_("Keep charging phones and other gadgets from the USB port while the laptop sleeps or is off.")
    persist = True
    backend = "ideapad_laptop: usb_charging"

    def attr(self):
        return ideapad_attr("usb_charging")


class CameraPower(SysfsToggle):
    id = "camera.power"
    category = "device"
    title = N_("Camera")
    subtitle = N_("Switch the built-in webcam on or off at the hardware level.")
    backend = "ideapad_laptop: camera_power"

    def attr(self):
        return ideapad_attr("camera_power")


class TouchpadEC(TouchpadBase, SysfsToggle):
    subtitle = N_("Enable or disable the touchpad in the embedded controller.")
    backend = "ideapad_laptop: touchpad"

    def attr(self):
        return ideapad_attr("touchpad")


FAN_MODES = {
    "0": (N_("Super silent"), N_("Lowest fan speed.")),
    "1": (N_("Standard"), N_("Default fan behaviour.")),
    "2": (N_("Dust cleaning"), N_("Spins the fans up briefly to blow out dust.")),
    "4": (N_("Efficient thermal dissipation"), N_("Higher fan speed for better cooling.")),
}


class FanMode(Feature):
    id = "fan.mode"
    category = "device"
    kind = CHOICE
    title = N_("Fan mode")
    subtitle = N_("Available on older IdeaPad models. Newer ones use the power mode instead.")
    backend = "ideapad_laptop: fan_mode"

    def available(self) -> bool:
        return ideapad_attr("fan_mode") is not None

    def get(self):
        value = sysfs.read(ideapad_attr("fan_mode"))
        if value == "133":  # some firmware reports super silent like this
            return "0"
        return value

    def choices(self):
        return [Choice(k, *v) for k, v in FAN_MODES.items()]

    def aliases(self):
        return {"silent": "0", "quiet": "0", "standard": "1", "normal": "1", "dust": "2",
                "clean": "2", "cooling": "4", "max": "4"}

    def set(self, value) -> None:
        sysfs.write(ideapad_attr("fan_mode"), value)
