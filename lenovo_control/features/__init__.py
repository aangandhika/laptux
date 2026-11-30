"""Feature registry.

`CANDIDATES` lists, for every feature id, the backends to try in order. The
first backend whose `available()` returns True is used. Adding support for
new hardware usually means adding one class and one entry here.
"""

from __future__ import annotations

from .base import CHOICE, RANGE, THRESHOLDS, TOGGLE, Choice, Feature, FeatureError  # noqa: F401
from .battery import ChargeBehaviour, ChargeThresholds, ChargeTypes, IdeapadConservationLegacy
from .devices import (
    AlwaysOnUsb,
    CameraPower,
    FanMode,
    FnLock,
    GnomeTouchpad,
    KbdBacklightSysfs,
    KbdBacklightUPower,
    MicMute,
    TouchpadEC,
)
from .graphics import EnvyControl, PrimeSelect
from .power import PlatformProfile, PowerProfilesDaemon

CANDIDATES: list[tuple[str, list[type[Feature]]]] = [
    ("battery.charge_mode", [ChargeTypes, IdeapadConservationLegacy]),
    ("battery.thresholds", [ChargeThresholds]),
    ("battery.charge_behaviour", [ChargeBehaviour]),
    ("power.profile", [PowerProfilesDaemon, PlatformProfile]),
    ("gpu.mode", [PrimeSelect, EnvyControl]),
    ("input.fn_lock", [FnLock]),
    ("input.kbd_backlight", [KbdBacklightUPower, KbdBacklightSysfs]),
    ("input.touchpad", [TouchpadEC, GnomeTouchpad]),
    ("device.usb_charging", [AlwaysOnUsb]),
    ("device.camera", [CameraPower]),
    ("audio.mic_mute", [MicMute]),
    ("device.fan_mode", [FanMode]),
]

FEATURE_IDS = [fid for fid, _ in CANDIDATES]


def resolve(feature_id: str) -> Feature | None:
    for fid, backends in CANDIDATES:
        if fid != feature_id:
            continue
        for backend in backends:
            feature = backend()
            try:
                if feature.available():
                    return feature
            except Exception:  # noqa: BLE001 - a misbehaving backend must not break detection
                continue
    return None


def detect() -> list[Feature]:
    """All features available on this machine, in display order."""
    found = []
    for fid in FEATURE_IDS:
        feature = resolve(fid)
        if feature is not None:
            found.append(feature)
    return found
