"""Charge limit and power mode through asusd, GPU mode through supergfxd (D-Bus, see dbus.py).

These backends are tried before the generic ones. While the daemon answers, Laptux changes the setting
through it, so the daemon's own configuration stays right and nothing fights over the sysfs file.
While the daemon is running or enabled but does not answer (asusctl older than 6.1, or the user is not
in one of the groups its D-Bus policy allows), the backend still takes the setting: it shows no value
and refuses changes with a hint, so the generic backends never write a file the daemon owns.

None of them is persistent: asusd writes its charge limit back when it starts, supergfxd keeps the
GPU mode in its own configuration.
"""

from __future__ import annotations

from ...backends.generic.battery import ChargeEndThreshold
from ...backends.generic.graphics import EnvyControl, PrimeSelect, gpu_mode_choice
from ...backends.generic.power import (
    LOW_POWER_BESIDE_QUIET,
    QUIET_BESIDE_LOW_POWER,
    _ProfileBase,
    profile_choice,
)
from ...core import sysfs
from ...core.commands import CommandError
from ...core.features import CHOICE, Choice, Feature
from ...core.i18n import N_, _
from . import dbus
from .dbus import ASUSD, SUPERGFXD

#: rog-platform's PlatformProfile, sent as `u` (asusctl 6.3, rog-platform/src/platform.rs).
PROFILES = {0: "balanced", 1: "performance", 2: "quiet", 3: "low-power", 4: "custom"}
PROFILE_NUMBERS = {name: number for number, name in PROFILES.items()}
_ORDER = ("low-power", "quiet", "balanced", "performance")

#: supergfxctl's GfxMode, sent as `u` (src/pci_device.rs).
GPU_MODES = {0: "hybrid", 1: "integrated", 2: "nvidia-no-modeset", 3: "vfio", 4: "egpu", 5: "dgpu", 6: "none"}
GPU_NUMBERS = {name: number for number, name in GPU_MODES.items()}
GPU_TEXT = {
    "nvidia-no-modeset": (N_("Hybrid without modeset"),
                          N_("Like Hybrid, for systems that boot with nvidia-drm.modeset=0.")),
    "vfio": (N_("VFIO"), N_("The NVIDIA GPU is handed to a virtual machine.")),
    "egpu": (N_("External GPU"), N_("Uses the ASUS XG Mobile external GPU.")),
    "dgpu": (N_("Discrete GPU (MUX)"),
             N_("The NVIDIA GPU drives the display through the MUX switch. Change it in asusctl or the firmware.")),
}
#: supergfxctl's UserActionRequired, the answer of SetMode.
ACTIONS = {
    0: N_("Log out and back in to finish switching the GPU mode."),
    1: N_("Restart the computer to finish switching the GPU mode."),
    2: N_("Switch to Integrated first, then to this mode."),
    3: N_("Turn the external GPU off first."),
}


def unreachable(daemon: str, tool: str) -> CommandError:
    return CommandError(_("Laptux cannot reach {daemon}, which manages this setting. Change it with {tool}, or see "
                          "the ASUS page of the documentation.").format(daemon=daemon, tool=tool))


class AsusdChargeLimit(ChargeEndThreshold):
    privileged = False
    persist = False
    backend = "asusd (D-Bus)"
    via = ASUSD.unit

    def _read(self) -> int | None:
        return dbus.number(dbus.get_property(ASUSD, "ChargeControlEndThreshold"))

    def available(self) -> bool:
        return self._read() is not None or (dbus.owns(ASUSD) and super().available())

    def bounds(self) -> tuple[int, int, int]:
        return (20, 100, 1)  # asusd refuses lower limits

    def get(self):
        return self._read()

    def set(self, value) -> None:
        if self._read() is None:
            raise unreachable("asusd", "asusctl")
        dbus.set_property(ASUSD, "ChargeControlEndThreshold", "y", int(value))


class AsusdPowerProfile(_ProfileBase):
    privileged = False
    persist = False
    backend = "asusd (D-Bus)"
    via = ASUSD.unit

    def _values(self) -> list[str]:
        names = [PROFILES.get(n) for n in dbus.numbers(dbus.get_property(ASUSD, "PlatformProfileChoices"))]
        return [name for name in _ORDER if name in names]  # "custom" is a state, never offered

    def available(self) -> bool:
        if len(self._values()) >= 2:
            return True
        return dbus.owns(ASUSD) and sysfs.exists(sysfs.path("/sys/firmware/acpi/platform_profile"))

    def get(self):
        number = dbus.number(dbus.get_property(ASUSD, "PlatformProfile"))
        return None if number is None else PROFILES.get(number)

    def choices(self) -> list[Choice]:
        values = self._values()
        if "low-power" in values and "quiet" in values:
            both = {"low-power": LOW_POWER_BESIDE_QUIET, "quiet": QUIET_BESIDE_LOW_POWER}
            return [Choice(v, *both[v]) if v in both else profile_choice(v) for v in values]
        return [profile_choice(v) for v in values]

    def set(self, value) -> None:
        if not self._values():
            raise unreachable("asusd", "asusctl")
        dbus.set_property(ASUSD, "PlatformProfile", "u", PROFILE_NUMBERS[value])


class SupergfxdMode(Feature):
    id = "gpu.mode"
    category = "gpu"
    kind = CHOICE
    title = N_("GPU mode")
    subtitle = N_("Switched by supergfxd. Some changes need you to log out or restart.")
    privileged = False
    persist = False
    volatile = False
    backend = "supergfxd (D-Bus)"
    via = SUPERGFXD.unit

    def __init__(self) -> None:
        self._action: int | None = None

    def _supported(self) -> list[str]:
        modes = [GPU_MODES.get(n) for n in dbus.numbers(dbus.call(SUPERGFXD, "Supported"))]
        return [mode for mode in modes if mode and mode != "none"]

    def available(self) -> bool:
        if self._supported():
            return True
        # Take the setting only where a generic backend would otherwise switch the GPU around supergfxd.
        return dbus.owns(SUPERGFXD) and any(backend().available() for backend in (PrimeSelect, EnvyControl))

    def get(self):
        number = dbus.number(dbus.call(SUPERGFXD, "Mode"))
        return None if number is None else GPU_MODES.get(number)

    def choices(self) -> list[Choice]:
        return [Choice(m, *GPU_TEXT[m]) if m in GPU_TEXT else gpu_mode_choice(m) for m in self._supported()]

    def aliases(self) -> dict[str, str]:
        return {"on-demand": "hybrid", "igpu": "integrated", "intel": "integrated"}

    def set(self, value) -> None:
        if not self._supported():
            raise unreachable("supergfxd", "supergfxctl")
        self._action = dbus.number(dbus.call_or_fail(SUPERGFXD, "SetMode", "u", str(GPU_NUMBERS[value])))

    def warning(self, value) -> str:
        message = ACTIONS.get(self._action) if self._action is not None else None
        return _(message) if message else ""
