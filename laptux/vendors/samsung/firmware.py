"""Galaxy Book settings that samsung-galaxybook exposes as firmware attributes (all `0` or `1`)."""

from __future__ import annotations

from ...backends.generic.firmware_attributes import FirmwareAttributeToggle
from ...core.i18n import N_

GALAXYBOOK = "samsung-galaxybook"  # the firmware-attributes device of the driver


class UsbCharging(FirmwareAttributeToggle):
    id = "usb.always_on"
    category = "device"
    title = N_("Always-on USB")
    subtitle = N_("Keep charging phones and other gadgets from the USB port while the laptop sleeps or is off.")
    backend = "samsung-galaxybook: usb_charging"
    volatile = False
    DEVICE, NAME = GALAXYBOOK, "usb_charging"


class PowerOnLidOpen(FirmwareAttributeToggle):
    id = "power.on_lid_open"
    category = "device"
    title = N_("Power on when opened")
    subtitle = N_("Starts the laptop when you open the lid.")
    backend = "samsung-galaxybook: power_on_lid_open"
    volatile = False
    DEVICE, NAME = GALAXYBOOK, "power_on_lid_open"


class BlockRecording(FirmwareAttributeToggle):
    id = "privacy.block_recording"
    category = "device"
    title = N_("Block camera and microphone")
    subtitle = N_("Turns off the built-in camera and microphone for every app, like Fn+F10.")
    backend = "samsung-galaxybook: block_recording"
    DEVICE, NAME = GALAXYBOOK, "block_recording"  # volatile: Fn+F10 changes it
