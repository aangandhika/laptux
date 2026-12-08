"""The feature model (SPEC.md §9).

A *feature* is one setting the user can see and change (charging mode, Fn Lock, power mode, ...),
named by a vendor-neutral ID such as `battery.charge_mode`. Several *backends* implement the same
ID: generic ones in `laptux.backends.generic`, vendor-specific ones in `laptux.vendors.<id>`. The
registry (`laptux.core.registry`) asks the matching vendor first, then the generic backends, and
uses the first one that is available on the running machine.

To add a backend, subclass `Feature` (or `CommandFeature` when an external tool or D-Bus service is
involved) and list it in the `BACKENDS` of its package.
"""

from __future__ import annotations

from dataclasses import dataclass

from . import curves, sysfs
from .commands import DemoStore
from .i18n import _

TOGGLE = "toggle"
CHOICE = "choice"
RANGE = "range"
CURVE = "curve"  # a fan curve (laptux.core.curves): the value is a curves.Curve

STABLE = "stable"  # mainline kernel interfaces and standard services, shown by default
EXPERIMENTAL = "experimental"  # attributes of out-of-tree drivers, shown only when the user opts in

_TRUE = {"1", "on", "true", "yes", "enable", "enabled"}
_FALSE = {"0", "off", "false", "no", "disable", "disabled"}


class FeatureError(Exception):
    """Raised when a backend cannot apply or read a value."""


@dataclass(frozen=True)
class Choice:
    value: str
    label: str
    description: str = ""


class Feature:
    id: str = ""
    category: str = ""
    kind: str = TOGGLE
    title: str = ""
    subtitle: str = ""
    #: Writing needs root (goes through the pkexec helper).
    privileged: bool = True
    #: Re-applied at boot/resume by the restore service.
    persist: bool = False
    #: The change only takes effect after a reboot.
    needs_reboot: bool = False
    #: Human readable description of the kernel/userspace interface used.
    backend: str = ""
    #: Can change behind our back (hotkeys, other apps)? Non-volatile values are
    #: read once and after changes instead of on every refresh.
    volatile: bool = True
    #: SPEC.md §9: the interface decides the tier, not where the driver comes from.
    tier: str = STABLE
    #: The systemd unit of a daemon this backend changes the setting through (such as asusd.service).
    #: That daemon is then no conflict for this setting (laptux.core.conflicts).
    via: str = ""

    @property
    def area(self) -> str:
        return self.id.split(".", 1)[0]

    @property
    def needs_root(self) -> bool:
        return self.privileged

    @property
    def persistent(self) -> bool:
        return self.persist

    # -- to implement -----------------------------------------------------
    def available(self) -> bool:
        raise NotImplementedError

    def get(self):
        raise NotImplementedError

    def set(self, value) -> None:
        raise NotImplementedError

    def choices(self) -> list[Choice]:
        return []

    def bounds(self) -> tuple[int, int, int]:
        return (0, 100, 1)

    def aliases(self) -> dict[str, str]:
        return {}

    def curve_size(self) -> int:
        """CURVE features: how many points the hardware takes."""
        return 0

    def write_again(self, value) -> bool:
        """Write `value` at restore even when it reads back the same.

        For settings whose driver keeps its own idea of the state, which the firmware may have dropped
        (asus-wmi fan curves after a resume).
        """
        return False

    def warning(self, value) -> str:
        """A caution shown after this value is applied (e.g. a fan mode that stops the fans), or ""."""
        return ""

    def takes_away_pointer(self, value) -> bool:
        """Could `value` leave the user without a pointer (a touchpad turned off)?

        The app then asks whether to keep it and puts the old value back after a countdown
        (SPEC.md §11.5), so a laptop without a mouse is never stuck.
        """
        return False

    # -- shared helpers ---------------------------------------------------
    def parse(self, raw):
        """Validate and normalise user input. Raises ValueError."""
        if self.kind == TOGGLE:
            if isinstance(raw, bool):
                return raw
            text = str(raw).strip().lower()
            if text in _TRUE:
                return True
            if text in _FALSE:
                return False
            raise ValueError(_("Expected on or off, got “{value}”.").format(value=raw))
        if self.kind == CHOICE:
            text = str(raw).strip()
            values = [c.value for c in self.choices()]
            for value in values:
                if value.lower() == text.lower():
                    return value
            alias = self.aliases().get(text.lower())
            if alias in values:
                return alias
            raise ValueError(_("Expected one of: {values}.").format(values=", ".join(values)))
        if self.kind == CURVE:
            return curves.parse(raw, self.curve_size())
        if self.kind == RANGE:
            try:
                number = int(str(raw).strip())
            except ValueError as exc:
                raise ValueError(_("Expected a whole number.")) from exc
            low, high, _step = self.bounds()
            if not low <= number <= high:
                raise ValueError(_("Expected a number between {low} and {high}.").format(low=low, high=high))
            return number
        raise ValueError(f"unsupported kind {self.kind}")

    def to_str(self, value) -> str:
        if self.kind == TOGGLE:
            return "on" if value else "off"
        if self.kind == CURVE:
            return curves.to_str(value)
        return str(value)

    def describe_value(self, value) -> str:
        if value is None:
            return _("Unknown")
        if self.kind == TOGGLE:
            return _("On") if value else _("Off")
        if self.kind == CURVE:
            return curves.describe(value)
        if self.kind == CHOICE:
            for choice in self.choices():
                if choice.value == value:
                    return _(choice.label)
        return str(value)

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"<{type(self).__name__} {self.id}>"


class SysfsToggle(Feature):
    """A 0/1 attribute file."""

    def attr(self) -> str | None:
        raise NotImplementedError

    def available(self) -> bool:
        return sysfs.exists(self.attr())

    def get(self):
        value = sysfs.read_int(self.attr())
        return None if value is None else value == 1

    def set(self, value) -> None:
        sysfs.write(self.attr(), "1" if value else "0")


class CommandFeature(Feature):
    """A feature backed by an external tool or D-Bus service.

    Subclasses implement `_available`, `_get`, `_set` (and `_choices` for
    choice features). In demo mode the values live in the demo store instead.
    """

    def _available(self) -> bool:
        raise NotImplementedError

    def _get(self):
        raise NotImplementedError

    def _set(self, value) -> None:
        raise NotImplementedError

    def _choices(self) -> list[Choice]:
        return []

    def _demo_choices(self) -> list[str] | None:
        stored = DemoStore.get(f"{self.id}:choices")
        return stored.split() if stored else None

    def _choice_for(self, value: str) -> Choice:
        return Choice(value, value)

    def available(self) -> bool:
        if sysfs.is_fake():
            return DemoStore.has(self.id)
        try:
            return self._available()
        except Exception:  # noqa: BLE001 - a broken tool simply means "not available"
            return False

    def get(self):
        if sysfs.is_fake():
            stored = DemoStore.get(self.id)
            return None if stored is None else self.parse(stored)
        return self._get()

    def set(self, value) -> None:
        if sysfs.is_fake():
            DemoStore.set(self.id, self.to_str(value))
            return
        self._set(value)

    def choices(self) -> list[Choice]:
        if sysfs.is_fake():
            return [self._choice_for(v) for v in (self._demo_choices() or [])]
        try:
            return self._choices()
        except Exception:  # noqa: BLE001
            return []
