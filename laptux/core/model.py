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
    "fan.cpu_curve",
    "fan.gpu_curve",
    "fan.mid_curve",
)

#: Fan curves per fan role (laptux.core.curves): CPU, GPU and the middle fan some ASUS laptops have.
FAN_CURVE_IDS: tuple[str, ...] = ("fan.cpu_curve", "fan.gpu_curve", "fan.mid_curve")

#: A write to the key turns these settings off in the firmware (asus-wmi drops custom fan curves when the
#: power mode changes), so Laptux writes them after it and writes the remembered ones again (SPEC.md §16).
REAPPLY_AFTER: dict[str, tuple[str, ...]] = {"power.profile": FAN_CURVE_IDS}

#: Read-only information (no setting behind it).
INFO_IDS: tuple[str, ...] = ("sensors.temperature", "sensors.fan_speed", "gpu.telemetry", "firmware.updates")


def valid_id(feature_id: str) -> bool:
    return bool(ID_PATTERN.match(feature_id))
