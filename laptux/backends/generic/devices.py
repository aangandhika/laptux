"""Keyboard backlight, touchpad and microphone through standard interfaces (SPEC.md §11.1)."""

from __future__ import annotations

import os
import re

from ...core import sysfs
from ...core.commands import output, run, which
from ...core.features import CHOICE, TOGGLE, Choice, CommandFeature, Feature
from ...core.i18n import N_


# --------------------------------------------------------------------------
# Keyboard backlight: UPower without root, the LED class through the helper otherwise
# --------------------------------------------------------------------------
def level_choices(maximum: int) -> list[Choice]:
    if maximum <= 1:
        names = [N_("Off"), N_("On")]
    elif maximum == 2:
        names = [N_("Off"), N_("Low"), N_("High")]
    elif maximum == 3:
        names = [N_("Off"), N_("Low"), N_("Medium"), N_("High")]
    else:
        names = [N_("Off")] + [str(i) for i in range(1, maximum + 1)]
    return [Choice(str(i), name) for i, name in enumerate(names)]


class _KbdBacklightBase(Feature):
    id = "keyboard.backlight"
    category = "input"
    kind = CHOICE
    title = N_("Keyboard backlight")
    subtitle = ""

    def aliases(self):
        result = {"off": "0"}
        choices = self.choices()
        if choices:
            result.update({"on": choices[-1].value, "max": choices[-1].value, "high": choices[-1].value})
            if len(choices) > 2:
                result["low"] = "1"
        return result


class KbdBacklightUPower(_KbdBacklightBase, CommandFeature):
    privileged = False
    backend = "UPower KbdBacklight (D-Bus)"
    _OBJECT = ["org.freedesktop.UPower", "/org/freedesktop/UPower/KbdBacklight",
               "org.freedesktop.UPower.KbdBacklight"]

    def _call(self, method: str, *args: str) -> str | None:
        return output(["busctl", "--system", "call", *self._OBJECT, method, *args], timeout=3)

    def _max(self) -> int:
        match = re.match(r"^i\s+(-?\d+)", self._call("GetMaxBrightness") or "")
        return int(match.group(1)) if match else 0

    def _available(self) -> bool:
        return self._max() > 0

    def _get(self):
        match = re.match(r"^i\s+(-?\d+)", self._call("GetBrightness") or "")
        return match.group(1) if match else None

    def _choices(self):
        return level_choices(self._max())

    def _set(self, value) -> None:
        run(["busctl", "--system", "call", *self._OBJECT, "SetBrightness", "i", str(value)], timeout=3)


class KbdBacklightSysfs(_KbdBacklightBase):
    privileged = True
    backend = "LED class: *::kbd_backlight"

    def _led(self) -> str | None:
        leds = sysfs.glob("/sys/class/leds/*::kbd_backlight")
        return leds[0] if leds else None

    def _attr(self, name: str) -> str | None:
        led = self._led()
        return os.path.join(led, name) if led else None

    def available(self) -> bool:
        return (sysfs.read_int(self._attr("max_brightness"), 0) or 0) > 0

    def get(self):
        value = sysfs.read_int(self._attr("brightness"))
        return None if value is None else str(value)

    def choices(self):
        return level_choices(sysfs.read_int(self._attr("max_brightness"), 1) or 1)

    def set(self, value) -> None:
        sysfs.write(self._attr("brightness"), value)


# --------------------------------------------------------------------------
# Touchpad through the desktop (works on Wayland, no root needed)
# --------------------------------------------------------------------------
TOUCHPAD_MODES = {
    "enabled": (N_("On"), ""),
    "disabled": (N_("Off"), ""),
    "disabled-on-external-mouse": (N_("Off when a mouse is connected"), ""),
}


def has_touchpad() -> bool:
    devices = sysfs.read(sysfs.path("/proc/bus/input/devices"), "") or ""
    return any("touchpad" in line.lower() for line in devices.splitlines() if line.startswith("N:"))


class TouchpadBase(Feature):
    """Shared by every `input.touchpad` backend."""

    id = "input.touchpad"
    category = "input"
    title = N_("Touchpad")

    def takes_away_pointer(self, value) -> bool:
        # Off as a switch (False) or through GNOME ("disabled"). "disabled-on-external-mouse" only
        # turns it off while a mouse is there to take over.
        return value is False or value == "disabled"


class GnomeTouchpad(TouchpadBase, CommandFeature):
    kind = CHOICE
    subtitle = N_("Applies to your GNOME session.")
    privileged = False
    backend = "GNOME (gsettings)"
    _KEY = ["org.gnome.desktop.peripherals.touchpad", "send-events"]

    def _available(self) -> bool:
        return (which("gsettings") is not None and has_touchpad()
                and output(["gsettings", "range", *self._KEY]) is not None)

    def _get(self):
        return (output(["gsettings", "get", *self._KEY]) or "").strip("'\"") or None

    def _choice_for(self, value: str) -> Choice:
        label, description = TOUCHPAD_MODES.get(value, (value, ""))
        return Choice(value, label, description)

    def _choices(self):
        return [self._choice_for(v) for v in TOUCHPAD_MODES]

    def aliases(self):
        return {"on": "enabled", "off": "disabled", "auto": "disabled-on-external-mouse"}

    def _set(self, value) -> None:
        run(["gsettings", "set", *self._KEY, value])


# --------------------------------------------------------------------------
# Microphone
# --------------------------------------------------------------------------
class MicMute(CommandFeature):
    id = "audio.mic_mute"
    category = "device"
    kind = TOGGLE
    title = N_("Mute microphone")
    subtitle = N_("Mutes the default input device (PipeWire or PulseAudio).")
    privileged = False
    backend = "PipeWire (wpctl) / PulseAudio (pactl)"

    def _tool(self) -> str | None:
        if which("wpctl") and output(["wpctl", "get-volume", "@DEFAULT_AUDIO_SOURCE@"], timeout=3):
            return "wpctl"
        if which("pactl") and output(["pactl", "get-source-mute", "@DEFAULT_SOURCE@"], timeout=3):
            return "pactl"
        return None

    def _available(self) -> bool:
        return self._tool() is not None

    def _get(self):
        tool = self._tool()
        if tool == "wpctl":
            return "[MUTED]" in (output(["wpctl", "get-volume", "@DEFAULT_AUDIO_SOURCE@"]) or "")
        if tool == "pactl":
            return "yes" in (output(["pactl", "get-source-mute", "@DEFAULT_SOURCE@"]) or "")
        return None

    def _set(self, value) -> None:
        flag = "1" if value else "0"
        if self._tool() == "wpctl":
            run(["wpctl", "set-mute", "@DEFAULT_AUDIO_SOURCE@", flag])
        else:
            run(["pactl", "set-source-mute", "@DEFAULT_SOURCE@", flag])
