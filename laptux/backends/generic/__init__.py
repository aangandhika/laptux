"""Generic backends: standard kernel interfaces and desktop services (SPEC.md §11.1).

They work on laptops of any brand. Vendor plugins are tried first (`laptux.core.registry`).
"""

from __future__ import annotations

from ...core.manifest import ENUM, INT, WriteRule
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

PS = "/sys/class/power_supply/*/"

#: What the privileged helper may write through these backends (SPEC.md §10).
WRITE_MANIFEST: tuple[WriteRule, ...] = (
    WriteRule("battery.charge_mode", (PS + "charge_types",), ENUM),
    WriteRule("battery.charge_start_threshold", (PS + "charge_control_start_threshold", PS + "charge_start_threshold"),
              INT, 0, 99),
    WriteRule("battery.charge_end_threshold", (PS + "charge_control_end_threshold", PS + "charge_stop_threshold"),
              INT, 1, 100),
    WriteRule("battery.charge_behaviour", (PS + "charge_behaviour",), ENUM),
    WriteRule("power.profile", ("/sys/firmware/acpi/platform_profile",), ENUM),
    WriteRule("keyboard.backlight", ("/sys/class/leds/*::kbd_backlight/brightness",), ENUM),
    WriteRule("gpu.mode", values=ENUM, commands=("prime-select", "envycontrol")),
)
