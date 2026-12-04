"""Settings of the out-of-tree msi-ec driver (DKMS) under /sys/devices/platform/msi-ec/.

The msi-ec driver in the official kernel (Linux 6.4 and newer) only adds the battery charge
thresholds to power_supply, which the generic backends handle. The DKMS driver
(https://github.com/MControlSuite/msi-ec) also creates the platform device `msi-ec` with the
attributes below. They exist only in that out-of-tree driver, so every backend here is tier
`experimental` (SPEC.md §9, §11.3), and none is re-applied at boot.

The driver shows an attribute only when it knows where the embedded controller of this firmware
keeps it, so each backend checks its own file rather than the directory: in debug mode the directory
exists even for firmware the driver does not support. The debug attributes (`debug/ec_set` and
others) are never used.

Value lists come from the driver's `available_shift_modes` and `available_fan_modes` files. The
driver publishes no list for `fn_key`, so its two values come from the driver's README.
"""

from __future__ import annotations

from ...core import sysfs
from ...core.features import CHOICE, EXPERIMENTAL, TOGGLE, Choice, Feature
from ...core.i18n import N_, _

MSI_EC = "/sys/devices/platform/msi-ec"

#: Attributes that show the DKMS driver supports this laptop's EC firmware.
SETTINGS = ("shift_mode", "fan_mode", "cooler_boost", "webcam", "fn_key")


def ec_attr(name: str) -> str | None:
    """The real path of an msi-ec attribute, or None when the driver does not offer it."""
    candidate = sysfs.path(f"{MSI_EC}/{name}")
    return candidate if sysfs.exists(candidate) else None


def ec_list(name: str) -> list[str]:
    """A newline-separated list such as available_shift_modes."""
    return (sysfs.read(ec_attr(name), "") or "").split()


def platform_device() -> bool:
    """True when the DKMS driver is loaded (the official kernel's msi-ec creates no platform device)."""
    return sysfs.exists(sysfs.path(MSI_EC))


def firmware_version() -> str:
    return sysfs.read(ec_attr("fw_version"), "") or ""


class _EcFeature(Feature):
    tier = EXPERIMENTAL
    privileged = True
    persist = False
    ATTR = ""

    def attr(self) -> str | None:
        return ec_attr(self.ATTR)


class _OnOff(_EcFeature):
    """An attribute that reads and takes "on" or "off"."""

    kind = TOGGLE

    def available(self) -> bool:
        return sysfs.read(self.attr()) in ("on", "off")

    def get(self):
        value = sysfs.read(self.attr())
        return None if value not in ("on", "off") else value == "on"

    def set(self, value) -> None:
        sysfs.write(self.attr(), "on" if value else "off")


class _FromList(_EcFeature):
    """A choice whose values the driver lists in `LIST` (one per line)."""

    kind = CHOICE
    LIST = ""
    TEXT: dict[str, tuple[str, str]] = {}
    #: Values the driver reports but that cannot be written (shown as a state).
    STATES: dict[str, str] = {}

    def _values(self) -> list[str]:
        # The driver lists them in its own order (G2_1: turbo, eco, comfort); show the known ones calmest first.
        values = ec_list(self.LIST) if self.attr() else []
        order = list(self.TEXT)
        return sorted(values, key=lambda v: order.index(v) if v in order else len(order))

    def available(self) -> bool:
        return len(self._values()) >= 2

    def get(self):
        value = sysfs.read(self.attr())
        return value or None

    def choices(self) -> list[Choice]:
        result = []
        for value in self._values():
            label, description = self.TEXT.get(value, (value.replace("_", " ").title(), ""))
            result.append(Choice(value, label, description))
        return result

    def describe_value(self, value) -> str:
        if isinstance(value, str) and value in self.STATES:
            return _(self.STATES[value])
        return super().describe_value(value)

    def set(self, value) -> None:
        sysfs.write(self.attr(), value)


SHIFT_MODE_TEXT = {
    "eco": (N_("Eco"), N_("Lowest clock speeds and power draw. Best on battery.")),
    "comfort": (N_("Comfort"), N_("Balanced clock speeds and fan noise for everyday use.")),
    "sport": (N_("Sport"), N_("Full clock speeds for demanding work.")),
    "turbo": (N_("Turbo"), N_("Highest power limits, with overclocking. Loud and hot; best when plugged in.")),
}


class ShiftMode(_FromList):
    id = "power.profile"
    category = "power"
    title = N_("Power mode")
    subtitle = N_("MSI shift mode, set in the embedded controller. The power mode in your desktop's quick "
                  "settings is a separate setting.")
    backend = "msi-ec (DKMS): shift_mode"
    ATTR, LIST = "shift_mode", "available_shift_modes"
    TEXT = SHIFT_MODE_TEXT
    STATES = {"unspecified": N_("Not set")}

    def aliases(self) -> dict[str, str]:
        values = set(self._values())
        fast = "sport" if "sport" in values else "turbo"
        wanted = {
            "quiet": "eco", "silent": "eco", "battery": "eco", "low": "eco", "low-power": "eco",
            "power-saver": "eco", "saver": "eco",
            "balanced": "comfort", "balance": "comfort", "normal": "comfort", "auto": "comfort",
            "performance": fast, "perf": fast, "high": fast,
            "max": "turbo", "max-power": "turbo", "extreme": "turbo",
        }
        return {alias: target for alias, target in wanted.items() if target in values}


FAN_MODE_TEXT = {
    "auto": (N_("Auto"), N_("The firmware sets the fan speed from the temperature.")),
    "silent": (N_("Silent (fans off)"), N_("Stops the fans. The laptop can overheat: use it only for light work "
                                           "and keep an eye on the temperatures.")),
    "basic": (N_("Basic"), N_("One fixed fan speed stored in the firmware.")),
    "advanced": (N_("Advanced"), N_("The fan curve stored in the firmware.")),
}


class FanMode(_FromList):
    id = "fan.mode"
    category = "device"
    title = N_("Fan mode")
    subtitle = N_("Fan behaviour set in the embedded controller. Silent turns the fans off.")
    backend = "msi-ec (DKMS): fan_mode"
    ATTR, LIST = "fan_mode", "available_fan_modes"
    TEXT = FAN_MODE_TEXT

    def aliases(self) -> dict[str, str]:
        values = set(self._values())
        wanted = {"automatic": "auto", "default": "auto", "standard": "auto", "normal": "auto", "quiet": "silent"}
        return {alias: target for alias, target in wanted.items() if target in values}

    def warning(self, value) -> str:
        if value == "silent":
            return _("The fans are off. Watch the temperatures and switch back to Auto under load.")
        return ""


class CoolerBoost(_OnOff):
    id = "fan.boost"
    category = "device"
    title = N_("Cooler Boost")
    subtitle = N_("Runs the fans at full speed for maximum cooling. Loud.")
    backend = "msi-ec (DKMS): cooler_boost"
    ATTR = "cooler_boost"


class Webcam(_OnOff):
    id = "camera.power"
    category = "device"
    title = N_("Camera")
    subtitle = N_("Switch the built-in webcam on or off, like the webcam key.")
    backend = "msi-ec (DKMS): webcam"
    ATTR = "webcam"


FN_KEY_TEXT = {
    "left": (N_("Fn left, Windows right"), N_("The Fn key sits to the left of the Windows key.")),
    "right": (N_("Fn right, Windows left"), N_("The Fn key sits to the right of the Windows key.")),
}


class FnKeyPosition(_EcFeature):
    """`fn_key` takes "left" or "right"; `win_key` is the same switch seen from the other key."""

    id = "keyboard.fn_win_swap"
    category = "input"
    kind = CHOICE
    title = N_("Fn and Windows keys")
    subtitle = N_("Swaps the Fn key and the Windows key.")
    backend = "msi-ec (DKMS): fn_key"
    ATTR = "fn_key"

    def available(self) -> bool:
        return sysfs.read(self.attr()) in FN_KEY_TEXT

    def get(self):
        value = sysfs.read(self.attr())
        return value if value in FN_KEY_TEXT else None

    def choices(self) -> list[Choice]:
        return [Choice(value, *text) for value, text in FN_KEY_TEXT.items()]

    def set(self, value) -> None:
        sysfs.write(self.attr(), value)
