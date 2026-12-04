"""Power mode (the vendor apps' "performance mode" or "intelligent cooling").

Preferred backend is power-profiles-daemon / tuned-ppd over D-Bus: it needs no
root, persists across reboots by itself and keeps GNOME/KDE in sync. Without
it we write ACPI `platform_profile` directly.
"""

from __future__ import annotations

import re

from ...core import sysfs
from ...core.commands import CommandError, output, run
from ...core.features import CHOICE, Choice, CommandFeature, Feature
from ...core.i18n import N_, _

PROFILE_TEXT = {
    "low-power": (N_("Quiet"), N_("Lowest fan noise and power draw. Best on battery.")),
    "quiet": (N_("Quiet"), N_("Lowest fan noise and power draw. Best on battery.")),
    "power-saver": (N_("Quiet"), N_("Lowest fan noise and power draw. Best on battery.")),
    "cool": (N_("Cool"), N_("Keeps the surface temperature low.")),
    "balanced": (N_("Balanced"), N_("Intelligent cooling: adapts performance and fan speed to what you are doing.")),
    "balanced-performance": (N_("Balanced performance"), N_("Leans towards performance while staying reasonably quiet.")),
    "performance": (N_("Performance"), N_("Maximum CPU and GPU power with faster fans. Best when plugged in.")),
    "max-power": (N_("Maximum power"), N_("Highest power limits. Can be very loud.")),
    "custom": (N_("Custom"), N_("Uses limits configured by firmware or another tool.")),
}
_ORDER = ["low-power", "quiet", "power-saver", "cool", "balanced", "balanced-performance",
          "performance", "max-power", "custom"]
#: Some drivers (alienware-wmi) offer both "low-power" and "quiet": then each gets its own name.
LOW_POWER_BESIDE_QUIET = (N_("Low power"), N_("The lowest power draw; slower. Best on battery."))
QUIET_BESIDE_LOW_POWER = (N_("Quiet"), N_("Keeps the fans quiet with moderate power limits."))


def profile_choice(value: str) -> Choice:
    label, description = PROFILE_TEXT.get(value, (value.replace("-", " ").title(), ""))
    return Choice(value, label, description)


def _sorted(values: list[str]) -> list[str]:
    return sorted(values, key=lambda v: _ORDER.index(v) if v in _ORDER else 99)


_ALIASES = {
    "quiet": "low-power", "silent": "low-power", "battery": "low-power", "eco": "low-power",
    "power-saver": "low-power", "saver": "low-power", "low": "low-power",
    "balance": "balanced", "normal": "balanced", "auto": "balanced",
    "perf": "performance", "extreme": "performance", "high": "performance", "turbo": "performance",
}


class _ProfileBase(Feature):
    id = "power.profile"
    category = "power"
    kind = CHOICE
    title = N_("Power mode")
    subtitle = N_("Power limits and fan behaviour set by the firmware.")

    def describe_value(self, value) -> str:
        if value is not None and value not in {c.value for c in self.choices()}:
            return _(profile_choice(value).label)  # a state such as "custom" that cannot be chosen here
        return super().describe_value(value)

    def aliases(self) -> dict[str, str]:
        # Map friendly names onto whatever this backend calls its modes.
        values = {c.value for c in self.choices()}
        lowest = next((v for v in ("power-saver", "low-power", "quiet") if v in values), None)
        result = {}
        for alias, target in _ALIASES.items():
            resolved = lowest if target == "low-power" else target
            if resolved is not None and resolved in values:
                result[alias] = resolved
        return result


_PPD_SERVICES = [
    ("org.freedesktop.UPower.PowerProfiles", "/org/freedesktop/UPower/PowerProfiles",
     "org.freedesktop.UPower.PowerProfiles"),
    ("net.hadess.PowerProfiles", "/net/hadess/PowerProfiles", "net.hadess.PowerProfiles"),
]


class PowerProfilesDaemon(_ProfileBase, CommandFeature):
    privileged = False
    backend = "power-profiles-daemon (D-Bus)"

    _service_cache: tuple[str, str, str] | None = None

    def _service(self) -> tuple[str, str, str]:
        if self._service_cache:
            return self._service_cache
        for service in _PPD_SERVICES:
            if output(["busctl", "--system", "get-property", *service, "ActiveProfile"], timeout=3):
                self._service_cache = service
                return service
        raise CommandError("power-profiles-daemon is not running")

    def _available(self) -> bool:
        return bool(self._service())

    def _get(self):
        text = output(["busctl", "--system", "get-property", *self._service(), "ActiveProfile"], timeout=3)
        match = re.match(r'^s\s+"(.*)"$', text or "")
        return match.group(1) if match else None

    def _choices(self) -> list[Choice]:
        text = output(["busctl", "--system", "get-property", *self._service(), "Profiles"], timeout=3) or ""
        values = re.findall(r'"Profile"\s+s\s+"([^"]+)"', text)
        return [profile_choice(v) for v in _sorted(list(dict.fromkeys(values)))]

    def _choice_for(self, value: str) -> Choice:
        return profile_choice(value)

    def _set(self, value) -> None:
        run(["busctl", "--system", "set-property", *self._service(), "ActiveProfile", "s", value], timeout=5)


class PlatformProfile(_ProfileBase):
    privileged = True
    backend = "ACPI platform_profile"

    def _attr(self) -> str:
        return sysfs.path("/sys/firmware/acpi/platform_profile")

    def available(self) -> bool:
        return sysfs.exists(self._attr()) and len(self._values()) >= 2

    def _values(self) -> list[str]:
        # "custom" is a state the kernel reports (drivers disagree, or Lenovo Gamezone runs with
        # changed power limits). Writing it to this file fails with EINVAL
        # (drivers/acpi/platform_profile.c), so it is shown but never offered.
        text = sysfs.read(sysfs.path("/sys/firmware/acpi/platform_profile_choices"), "") or ""
        return _sorted([value for value in text.split() if value != "custom"])

    def get(self):
        return sysfs.read(self._attr())

    def choices(self) -> list[Choice]:
        values = self._values()
        if "low-power" in values and "quiet" in values:
            both = {"low-power": LOW_POWER_BESIDE_QUIET, "quiet": QUIET_BESIDE_LOW_POWER}
            return [Choice(v, *both[v]) if v in both else profile_choice(v) for v in values]
        return [profile_choice(v) for v in values]

    def set(self, value) -> None:
        sysfs.write(self._attr(), value)
