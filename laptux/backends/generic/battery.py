"""Battery charging through the standard power_supply class (SPEC.md §11.1).

* `battery.charge_mode`            `charge_types` (ideapad_laptop since Linux 6.17, Rapid Charge since
                                   6.19; also Dell and others)
* `battery.charge_start_threshold` `charge_control_start_threshold`
* `battery.charge_end_threshold`   `charge_control_end_threshold` (ThinkPad, ASUS, Framework, MSI...)
* `battery.charge_behaviour`       pause charging / force discharge (ThinkPad)

Only attributes that exist are offered, and every choice is read from the hardware.
"""

from __future__ import annotations

import os

from ...core import sysfs
from ...core.features import CHOICE, RANGE, Choice, Feature
from ...core.i18n import N_, _
from ...core.model import END_THRESHOLD, START_THRESHOLD
from .power_supply import battery_dirs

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


class ChargeModeBase(Feature):
    """Shared by every `battery.charge_mode` backend, generic or vendor."""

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


class ChargeTypes(ChargeModeBase):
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


# --------------------------------------------------------------------------
# Start and stop thresholds: two IDs (SPEC.md §9). The kernel rejects start >= stop, so writes that
# change both go through `laptux.core.registry.write_order`.
# --------------------------------------------------------------------------
class _Threshold(Feature):
    category = "battery"
    kind = RANGE
    persist = True
    backend = "power_supply: charge_control_*_threshold"
    NAMES: tuple[str, ...] = ()
    LOW, HIGH = 0, 100

    def attrs(self) -> list[str]:
        found = []
        for directory in battery_dirs():
            name = next((n for n in self.NAMES if os.path.exists(os.path.join(directory, n))), None)
            if name:
                found.append(os.path.join(directory, name))
        return found

    def available(self) -> bool:
        return bool(self.attrs())

    def get(self):
        attrs = self.attrs()
        return sysfs.read_int(attrs[0]) if attrs else None

    def bounds(self) -> tuple[int, int, int]:
        return (self.LOW, self.HIGH, 1)

    def describe_value(self, value) -> str:
        return _("Unknown") if value is None else f"{value}%"

    def set(self, value) -> None:
        for attr in self.attrs():
            sysfs.write(attr, int(value))


class ChargeStartThreshold(_Threshold):
    id = START_THRESHOLD
    title = N_("Start charging below")
    NAMES = ("charge_control_start_threshold", "charge_start_threshold")
    LOW, HIGH = 0, 99


class ChargeEndThreshold(_Threshold):
    id = END_THRESHOLD
    title = N_("Stop charging at")
    NAMES = ("charge_control_end_threshold", "charge_stop_threshold")
    LOW, HIGH = 1, 100


def parse_thresholds(raw, has_start: bool, current_start: int | None) -> dict[str, int]:
    """Turn "80" or "75-80" (CLI) or (start, end) (GUI) into values for the two threshold IDs.

    Without a start value the current start is kept when it is below the new stop, otherwise it
    moves to just below it. Laptops without a start threshold only get the stop value.
    """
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
    values = {END_THRESHOLD: end}
    if not has_start:
        return values
    if start is None:
        start = current_start if current_start is not None else end - 5
        start = max(0, min(start, end - 1))
    elif not 0 <= start < end:
        raise ValueError(_("The start threshold must be lower than the stop threshold."))
    values[START_THRESHOLD] = start
    return values


def describe_thresholds(start: int | None, end: int | None) -> str:
    if end is None:
        return _("Unknown")
    if start is None:
        return _("Stop at {end}%").format(end=end)
    return _("Start at {start}%, stop at {end}%").format(start=start, end=end)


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
