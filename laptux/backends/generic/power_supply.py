"""Read-only battery and adapter information (health, capacity, power draw)."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass

from ...core import sysfs

POWER_SUPPLY = "/sys/class/power_supply"
#: A name handed over as bytes: "0x4C 0x32 0x30 0x4D" (IdeaPad Gaming 3 15ACH6, upower shows the same).
HEX_BYTES = re.compile(r"0x[0-9A-Fa-f]{2}(?: 0x[0-9A-Fa-f]{2})*")


def battery_dirs() -> list[str]:
    """System batteries (not mice/headsets, which report scope=Device)."""
    found = []
    for directory in sysfs.glob(f"{POWER_SUPPLY}/*"):
        if sysfs.read(os.path.join(directory, "type")) != "Battery":
            continue
        if (sysfs.read(os.path.join(directory, "scope"), "System") or "System") == "Device":
            continue
        found.append(directory)
    return found


def adapter_dirs() -> list[str]:
    found = []
    for directory in sysfs.glob(f"{POWER_SUPPLY}/*"):
        if sysfs.read(os.path.join(directory, "type")) in ("Mains", "USB", "USB_C", "USB_PD"):
            found.append(directory)
    return found


def ac_online() -> bool | None:
    states = [sysfs.read_int(os.path.join(d, "online")) for d in adapter_dirs()]
    states = [s for s in states if s is not None]
    if not states:
        return None
    return any(s == 1 for s in states)


@dataclass
class BatteryInfo:
    name: str
    status: str = "Unknown"
    capacity: int | None = None
    energy_now_wh: float | None = None
    energy_full_wh: float | None = None
    energy_design_wh: float | None = None
    power_w: float | None = None
    voltage_v: float | None = None
    cycle_count: int | None = None
    manufacturer: str = ""
    model: str = ""
    technology: str = ""

    @property
    def health_percent(self) -> float | None:
        if self.energy_full_wh and self.energy_design_wh:
            return min(100.0 * self.energy_full_wh / self.energy_design_wh, 120.0)
        return None

    @property
    def health_rating(self) -> str:
        health = self.health_percent
        if health is None:
            return "unknown"
        if health >= 80:
            return "good"
        if health >= 60:
            return "fair"
        return "poor"

    @property
    def is_charging(self) -> bool:
        return self.status == "Charging"

    @property
    def is_discharging(self) -> bool:
        return self.status == "Discharging"

    @property
    def hours_remaining(self) -> float | None:
        """Hours until empty (discharging) or full (charging)."""
        if not self.power_w or self.power_w < 0.5 or self.energy_now_wh is None:
            return None
        if self.is_discharging:
            return self.energy_now_wh / self.power_w
        if self.is_charging and self.energy_full_wh:
            return max(self.energy_full_wh - self.energy_now_wh, 0) / self.power_w
        return None


def _micro(directory: str, name: str) -> float | None:
    value = sysfs.read_int(os.path.join(directory, name))
    return None if value is None else value / 1_000_000


def battery_name(text: str) -> str:
    """A battery's maker or model as people read it: hex bytes are decoded up to the first NUL byte."""
    if not HEX_BYTES.fullmatch(text):
        return text
    raw = bytes(int(token, 16) for token in text.split()).split(b"\0", 1)[0]
    return "".join(char for char in raw.decode("latin-1") if char.isprintable()).strip()


def read_battery(directory: str) -> BatteryInfo:
    info = BatteryInfo(name=os.path.basename(directory))
    info.status = sysfs.read(os.path.join(directory, "status"), "Unknown") or "Unknown"
    info.capacity = sysfs.read_int(os.path.join(directory, "capacity"))
    info.cycle_count = sysfs.read_int(os.path.join(directory, "cycle_count"))
    if info.cycle_count == 0:
        info.cycle_count = None  # most firmware reports 0 when it does not count cycles
    info.manufacturer = battery_name(sysfs.read(os.path.join(directory, "manufacturer"), "") or "")
    info.model = battery_name(sysfs.read(os.path.join(directory, "model_name"), "") or "")
    info.technology = sysfs.read(os.path.join(directory, "technology"), "") or ""

    voltage = _micro(directory, "voltage_now")
    info.voltage_v = voltage

    if sysfs.exists(os.path.join(directory, "energy_full")):
        info.energy_now_wh = _micro(directory, "energy_now")
        info.energy_full_wh = _micro(directory, "energy_full")
        info.energy_design_wh = _micro(directory, "energy_full_design")
    elif sysfs.exists(os.path.join(directory, "charge_full")):
        # Some firmware reports charge (µAh) instead of energy (µWh).
        nominal = _micro(directory, "voltage_min_design") or voltage
        if nominal:
            for attr, target in (("charge_now", "energy_now_wh"), ("charge_full", "energy_full_wh"),
                                 ("charge_full_design", "energy_design_wh")):
                charge = _micro(directory, attr)
                setattr(info, target, None if charge is None else charge * nominal)

    power = _micro(directory, "power_now")
    if power is None:
        current = _micro(directory, "current_now")
        if current is not None and voltage:
            power = current * voltage
    info.power_w = abs(power) if power is not None else None

    if info.capacity is None and info.energy_now_wh and info.energy_full_wh:
        info.capacity = round(100 * info.energy_now_wh / info.energy_full_wh)
    return info


def batteries() -> list[BatteryInfo]:
    return [read_battery(d) for d in battery_dirs()]
