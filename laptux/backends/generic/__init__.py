"""Generic backends: standard kernel interfaces and desktop services (SPEC.md §11.1).

They work on laptops of any brand. Vendor plugins are tried first (`laptux.core.registry`).
"""

from __future__ import annotations

from .battery import ChargeBehaviour, ChargeEndThreshold, ChargeStartThreshold, ChargeTypes
from .devices import GnomeTouchpad, KbdBacklightSysfs, KbdBacklightUPower, MicMute
from .graphics import EnvyControl, PrimeSelect
from .power import PlatformProfile, PowerProfilesDaemon

#: Feature ID -> backends, in the order they are tried.
BACKENDS: dict[str, list] = {
    "battery.charge_mode": [ChargeTypes],
    "battery.charge_start_threshold": [ChargeStartThreshold],
    "battery.charge_end_threshold": [ChargeEndThreshold],
    "battery.charge_behaviour": [ChargeBehaviour],
    "power.profile": [PowerProfilesDaemon, PlatformProfile],
    "gpu.mode": [PrimeSelect, EnvyControl],
    "keyboard.backlight": [KbdBacklightUPower, KbdBacklightSysfs],
    "input.touchpad": [GnomeTouchpad],
    "audio.mic_mute": [MicMute],
}
