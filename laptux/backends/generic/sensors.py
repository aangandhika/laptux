"""Temperatures and fan speeds from hwmon, read-only (SPEC.md §11.1).

Every chip under /sys/class/hwmon reports `temp*_input` (millidegrees Celsius) and `fan*_input`
(RPM), with an optional `*_label`. Nothing here needs root, and reading never wakes up a device
that is asleep (drivers report the last value or fail, and failures are skipped).
"""

from __future__ import annotations

import os
import re
from collections import Counter
from dataclasses import dataclass, replace

from ...core import sysfs

TEMPERATURE, FAN = "sensors.temperature", "sensors.fan_speed"
_INPUT = re.compile(r"^(temp|fan)(\d+)_input$")

# Friendlier names for common chips.
CHIP_NAMES = {
    "k10temp": "CPU", "coretemp": "CPU", "zenpower": "CPU", "cpu_thermal": "CPU",
    "amdgpu": "AMD GPU", "nouveau": "NVIDIA GPU", "i915": "Intel GPU", "xe": "Intel GPU",
    "nvme": "SSD", "acpitz": "Mainboard", "thinkpad": "ThinkPad", "iwlwifi_1": "Wi-Fi", "cros_ec": "EC", "hp": "HP",
    "alienware_wmi": "Dell", "acer": "Acer", "asus": "ASUS", "aorus_laptop": "Gigabyte", "gigabyte_laptop": "Gigabyte",
}
#: Labels for chips whose driver gives none but numbers its channels the same way on every model
#: (acer-wmi: drivers/platform/x86/acer-wmi.c, acer_wmi_temp/fan_channel_to_sensor_id; gigabyte-laptop-wmi:
#: its HWMON.md).
_GIGABYTE = {"temp1": "CPU", "temp2": "GPU", "temp3": "Mainboard", "fan1": "CPU fan", "fan2": "GPU fan"}
CHANNEL_LABELS = {
    "acer": {"temp1": "CPU", "temp2": "GPU", "fan1": "CPU fan", "fan2": "GPU fan"},
    "aorus_laptop": _GIGABYTE,
    "gigabyte_laptop": _GIGABYTE,
}


@dataclass(frozen=True)
class Reading:
    id: str  # TEMPERATURE or FAN
    chip: str  # hwmon name, e.g. k10temp
    label: str  # e.g. "CPU · Tctl"
    value: float  # °C or RPM

    @property
    def unit(self) -> str:
        return "°C" if self.id == TEMPERATURE else "RPM"

    def text(self) -> str:
        return f"{self.value:.0f} {self.unit}"


def read_sensors() -> list[Reading]:
    """Temperatures first, then fans, chip by chip."""
    temperatures, fans = [], []
    for chip_dir in sysfs.glob("/sys/class/hwmon/hwmon*"):
        chip = sysfs.read(os.path.join(chip_dir, "name"), "") or os.path.basename(chip_dir)
        name = CHIP_NAMES.get(chip, chip)
        try:
            entries = os.listdir(chip_dir)
        except OSError:
            continue
        inputs = sorted((m.group(1), int(m.group(2))) for m in map(_INPUT.match, entries) if m)
        for kind, number in inputs:
            raw = sysfs.read_int(os.path.join(chip_dir, f"{kind}{number}_input"))
            if raw is None:
                continue
            label = (sysfs.read(os.path.join(chip_dir, f"{kind}{number}_label"), "")
                     or CHANNEL_LABELS.get(chip, {}).get(f"{kind}{number}", ""))
            if not label:
                label = "" if kind == "temp" else "fan"
                label = f"{label} {number}".strip() if number > 1 or kind == "fan" else label
            title = f"{name} · {label}" if label else name
            if kind == "temp":
                if -40_000 <= raw <= 150_000:  # unplugged probes report nonsense
                    temperatures.append(Reading(TEMPERATURE, chip, title, raw / 1000))
            else:
                fans.append(Reading(FAN, chip, title, float(raw)))
    return _numbered(temperatures + fans)


def _numbered(readings: list[Reading]) -> list[Reading]:
    """Labels name the readings on screen, so repeated ones get a number: "Dell · CPU Fan 1", "Dell · CPU Fan 2"."""
    total, seen = Counter(r.label for r in readings), Counter[str]()
    result = []
    for reading in readings:
        if total[reading.label] > 1:
            seen[reading.label] += 1
            reading = replace(reading, label=f"{reading.label} {seen[reading.label]}")
        result.append(reading)
    return result
