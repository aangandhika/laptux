"""Battery charging features.

* `battery.charge_mode`  Standard / Conservation / Rapid Charge
    - `charge_types` (Linux 6.17+ for IdeaPad/Legion/Yoga/LOQ/ThinkBook,
      Rapid Charge exposed since 6.19; also used by Dell and others)
    - legacy `VPC2004:*/conservation_mode` (Linux 4.14+)
* `battery.thresholds`   start/stop percentages (ThinkPad, ASUS, Framework...)
* `battery.charge_behaviour` pause charging / force discharge (ThinkPad)
"""

from __future__ import annotations

import os

from ..backends.generic.power_supply import battery_dirs
from ..core import sysfs
from ..core.i18n import N_, _
from .base import CHOICE, THRESHOLDS, Choice, Feature

VPC = "/sys/bus/platform/devices/VPC2004:*"


def ideapad_attr(name: str) -> str | None:
    for directory in sysfs.glob(VPC):
        candidate = os.path.join(directory, name)
        if os.path.exists(candidate):
            return candidate
    return None


CHARGE_MODE_TEXT = {
    "standard": (N_("Standard"), N_("Charges the battery to 100%.")),
    "conservation": (
        N_("Conservation mode"),
        N_("Stops charging at about 60–80% (depends on the model) while plugged in. "
           "The laptop then runs straight from the adapter and the battery only rests. "
           "Best if you keep the charger connected all day."),
    ),
    "rapid": (N_("Rapid Charge"), N_("Charges faster with higher power. More heat; use it only when you need it.")),
    "adaptive": (N_("Adaptive"), N_("Firmware decides how to charge based on your usage.")),
    "custom": (N_("Custom"), N_("Uses the start/stop thresholds below.")),
    "trickle": (N_("Trickle"), N_("Very slow charging.")),
    "bypass": (N_("Bypass"), N_("The adapter powers the laptop directly.")),
}

_TOKEN_TO_VALUE = {
    "Standard": "standard",
    "Long_Life": "conservation",
    "Fast": "rapid",
    "Adaptive": "adaptive",
    "Custom": "custom",
    "Trickle": "trickle",
    "Bypass": "bypass",
}
_VALUE_TO_TOKEN = {v: k for k, v in _TOKEN_TO_VALUE.items()}
_PREFERRED_ORDER = ["standard", "conservation", "rapid", "adaptive", "custom", "trickle", "bypass"]


def charge_mode_choice(value: str) -> Choice:
    label, description = CHARGE_MODE_TEXT.get(value, (value.replace("_", " ").title(), ""))
    return Choice(value, label, description)


class _ChargeModeBase(Feature):
    id = "battery.charge_mode"
    category = "battery"
    kind = CHOICE
    title = N_("Charging mode")
    subtitle = N_("How the battery charges while the adapter is connected.")
    persist = True

    def aliases(self) -> dict[str, str]:
        return {
            "normal": "standard", "off": "standard", "full": "standard",
            "long_life": "conservation", "long-life": "conservation", "longlife": "conservation",
            "conserve": "conservation", "on": "conservation",
            "fast": "rapid", "rapid-charge": "rapid", "rapid_charge": "rapid",
        }


class ChargeTypes(_ChargeModeBase):
    backend = "power_supply: charge_types"

    def _attrs(self) -> list[str]:
        return [os.path.join(d, "charge_types") for d in battery_dirs()
                if os.path.exists(os.path.join(d, "charge_types"))]

    def _state(self) -> tuple[list[str], str | None]:
        attrs = self._attrs()
        return sysfs.parse_bracket_list(sysfs.read(attrs[0])) if attrs else ([], None)

    def available(self) -> bool:
        tokens, _active = self._state()
        return len(tokens) >= 2

    def get(self):
        _tokens, active = self._state()
        if active is None:
            return None
        return _TOKEN_TO_VALUE.get(active, active.lower())

    def choices(self) -> list[Choice]:
        tokens, _active = self._state()
        values = [_TOKEN_TO_VALUE.get(t, t.lower()) for t in tokens]
        values.sort(key=lambda v: _PREFERRED_ORDER.index(v) if v in _PREFERRED_ORDER else 99)
        return [charge_mode_choice(v) for v in values]

    def set(self, value) -> None:
        token = _VALUE_TO_TOKEN.get(value)
        if token is None:
            tokens, _active = self._state()
            token = next((t for t in tokens if t.lower() == value), value)
        for attr in self._attrs():
            sysfs.write(attr, token)


class IdeapadConservationLegacy(_ChargeModeBase):
    """Kernels older than 6.17 only expose this boolean (no Rapid Charge)."""

    backend = "ideapad_laptop: conservation_mode"

    def available(self) -> bool:
        return ideapad_attr("conservation_mode") is not None

    def get(self):
        value = sysfs.read_int(ideapad_attr("conservation_mode"))
        if value is None:
            return None
        return "conservation" if value == 1 else "standard"

    def choices(self) -> list[Choice]:
        return [charge_mode_choice("standard"), charge_mode_choice("conservation")]

    def set(self, value) -> None:
        sysfs.write(ideapad_attr("conservation_mode"), "1" if value == "conservation" else "0")


class ChargeThresholds(Feature):
    id = "battery.thresholds"
    category = "battery"
    kind = THRESHOLDS
    title = N_("Charge thresholds")
    subtitle = N_("Start charging below the first value and stop at the second.")
    persist = True
    backend = "power_supply: charge_control_*_threshold"

    START_NAMES = ("charge_control_start_threshold", "charge_start_threshold")
    END_NAMES = ("charge_control_end_threshold", "charge_stop_threshold")

    def _pairs(self) -> list[tuple[str | None, str]]:
        pairs = []
        for directory in battery_dirs():
            end = next((os.path.join(directory, n) for n in self.END_NAMES
                        if os.path.exists(os.path.join(directory, n))), None)
            if not end:
                continue
            start = next((os.path.join(directory, n) for n in self.START_NAMES
                          if os.path.exists(os.path.join(directory, n))), None)
            pairs.append((start, end))
        return pairs

    def available(self) -> bool:
        return bool(self._pairs())

    def has_start(self) -> bool:
        pairs = self._pairs()
        return bool(pairs) and pairs[0][0] is not None

    def get(self):
        pairs = self._pairs()
        if not pairs:
            return None
        start, end = pairs[0]
        return (sysfs.read_int(start) if start else None, sysfs.read_int(end))

    def parse(self, raw):
        if isinstance(raw, (tuple, list)):
            start, end = (raw[0], raw[1]) if len(raw) == 2 else (None, raw[0])
        else:
            text = str(raw).strip().replace(":", "-").replace(",", "-").replace(" ", "")
            parts = [p for p in text.split("-") if p != ""]
            if len(parts) == 1:
                start, end = None, parts[0]
            elif len(parts) == 2:
                start, end = parts
            else:
                raise ValueError(_("Expected STOP or START-STOP, for example 80 or 75-80."))
        try:
            end = int(end)
            start = None if start is None else int(start)
        except (TypeError, ValueError) as exc:
            raise ValueError(_("Expected STOP or START-STOP, for example 80 or 75-80.")) from exc
        if not 1 <= end <= 100:
            raise ValueError(_("The stop threshold must be between 1 and 100."))
        if start is not None:
            if not 0 <= start < end:
                raise ValueError(_("The start threshold must be lower than the stop threshold."))
            if not self.has_start():
                start = None
        elif self.has_start():
            current = self.get()
            current_start = current[0] if current and current[0] is not None else end - 5
            start = max(0, min(current_start, end - 1))
        return (start, end)

    def to_str(self, value) -> str:
        start, end = value
        return f"{end}" if start is None else f"{start}-{end}"

    def describe_value(self, value) -> str:
        if not value:
            return _("Unknown")
        start, end = value
        if start is None:
            return _("Stop at {end}%").format(end=end)
        return _("Start at {start}%, stop at {end}%").format(start=start, end=end)

    def set(self, value) -> None:
        start, end = value
        for start_attr, end_attr in self._pairs():
            if start is None or start_attr is None:
                sysfs.write(end_attr, end)
                continue
            current_end = sysfs.read_int(end_attr, 100)
            # The kernel rejects start >= end, so order the two writes.
            if start >= current_end:
                sysfs.write(end_attr, end)
                sysfs.write(start_attr, start)
            else:
                sysfs.write(start_attr, start)
                sysfs.write(end_attr, end)


BEHAVIOUR_TEXT = {
    "auto": (N_("Automatic"), N_("Normal charging.")),
    "inhibit-charge": (N_("Pause charging"), N_("Do not charge even when plugged in.")),
    "force-discharge": (N_("Discharge on adapter"), N_("Run from the battery even when plugged in (for calibration).")),
}


class ChargeBehaviour(Feature):
    id = "battery.charge_behaviour"
    category = "battery"
    kind = CHOICE
    title = N_("Charge behaviour")
    subtitle = N_("Temporary override. Resets to automatic after a reboot.")
    backend = "power_supply: charge_behaviour"

    def _attr(self) -> str | None:
        for directory in battery_dirs():
            candidate = os.path.join(directory, "charge_behaviour")
            if os.path.exists(candidate):
                return candidate
        return None

    def available(self) -> bool:
        tokens, _active = sysfs.parse_bracket_list(sysfs.read(self._attr()))
        return len(tokens) >= 2

    def get(self):
        return sysfs.parse_bracket_list(sysfs.read(self._attr()))[1]

    def choices(self) -> list[Choice]:
        tokens, _active = sysfs.parse_bracket_list(sysfs.read(self._attr()))
        result = []
        for token in tokens:
            label, description = BEHAVIOUR_TEXT.get(token, (token, ""))
            result.append(Choice(token, label, description))
        return result

    def set(self, value) -> None:
        sysfs.write(self._attr(), value)
