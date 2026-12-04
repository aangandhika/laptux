"""Feature IDs (SPEC.md §9): vendor-neutral, `<area>.<name>`, listed in display order."""

from __future__ import annotations

import re

ID_PATTERN = re.compile(r"^[a-z][a-z_]*\.[a-z][a-z_]*$")

START_THRESHOLD = "battery.charge_start_threshold"
END_THRESHOLD = "battery.charge_end_threshold"

#: Settings, in the order the CLI and the GUI show them.
FEATURE_IDS: tuple[str, ...] = (
    "battery.charge_mode",
    START_THRESHOLD,
    END_THRESHOLD,
    "battery.charge_behaviour",
    "power.profile",
    "gpu.mode",
    "keyboard.fn_lock",
    "keyboard.backlight",
    "keyboard.fn_win_swap",
    "input.touchpad",
    "usb.always_on",
    "power.on_lid_open",
    "camera.power",
    "privacy.block_recording",
    "audio.mic_mute",
    "fan.mode",
    "fan.boost",
    "fan.cpu_boost",
    "fan.gpu_boost",
)

#: Read-only information (no setting behind it).
INFO_IDS: tuple[str, ...] = ("sensors.temperature", "sensors.fan_speed", "gpu.telemetry", "firmware.updates")


def valid_id(feature_id: str) -> bool:
    return bool(ID_PATTERN.match(feature_id))
