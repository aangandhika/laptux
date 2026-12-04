"""Fan curves (SPEC.md §9, §16): the fan speed at each temperature, run by the firmware.

A curve is a list of points, each a temperature in °C and a fan speed in percent, or the firmware's own
curve. Its text form, used by the CLI, the helper and state.json, is `firmware` or the points as
`TEMPERATURE:SPEED` pairs separated by commas, for example
`30:0,40:10,50:20,60:35,70:50,80:70,90:90,100:100`. The CLI also takes asusctl's form, `30c:0%,40c:10%,…`.

Laptux checks every curve before it is written, in the feature and again in the helper (SPEC.md §10):

* exactly as many points as the hardware has;
* temperatures within TEMPERATURE and speeds within 0–100 %;
* neither temperatures nor speeds go down from one point to the next (asus-wmi refuses such curves too);
* the floor (FLOOR): from 80 °C the fans run at least 20 %, from 90 °C at least 40 %.

For the floor, the speed at a temperature is the speed of the last point at or below it, and 0 below the
first point: the lowest speed a firmware could make of the curve. The floor catches curves that leave the
fans almost off while the laptop is hot. It is Laptux's own limit, kept low so that the firmware's curves
pass; the example curve in asusctl's tests (`30c:1%,…,79c:31%,89c:49%,99c:56%,109c:58%`) does.
"""

from __future__ import annotations

from dataclasses import dataclass

from .i18n import _

FIRMWARE_TEXT = "firmware"
#: Temperatures a point may have, in °C.
TEMPERATURE = (0, 120)
#: (temperature in °C, lowest speed in %): from that temperature on, the fans run at least that fast.
FLOOR = ((80, 20), (90, 40))


@dataclass(frozen=True)
class Curve:
    """Points as (temperature °C, speed %). No points: the firmware's own curve."""

    points: tuple[tuple[int, int], ...] = ()

    @property
    def firmware(self) -> bool:
        return not self.points


FIRMWARE = Curve()


def speed_at(points, temperature: int) -> int:
    """The speed of the last point at or below `temperature`, 0 below the first point."""
    speed = 0
    for point_temperature, point_speed in points:
        if point_temperature > temperature:
            break
        speed = point_speed
    return speed


def check(curve: Curve, size: int, low: int | None = None, high: int | None = None) -> None:
    """Raise ValueError unless `curve` is the firmware curve or a curve Laptux may write."""
    if curve.firmware:
        return
    low = TEMPERATURE[0] if low is None else low
    high = TEMPERATURE[1] if high is None else high
    points = curve.points
    if len(points) != size:
        raise ValueError(_("This fan curve needs {count} points, got {got}.").format(count=size, got=len(points)))
    for temperature, speed in points:
        if not low <= temperature <= high:
            raise ValueError(_("Temperatures must be between {low} and {high} °C.").format(low=low, high=high))
        if not 0 <= speed <= 100:
            raise ValueError(_("Fan speeds must be between 0 and 100%."))
    for (temperature, speed), (next_temperature, next_speed) in zip(points, points[1:], strict=False):
        if next_temperature < temperature:
            raise ValueError(_("The temperatures of a fan curve must not go down ({first} °C, then {second} °C).")
                             .format(first=temperature, second=next_temperature))
        if next_speed < speed:
            raise ValueError(_("The fan speeds of a fan curve must not go down ({first}%, then {second}%).")
                             .format(first=speed, second=next_speed))
    for temperature, lowest in FLOOR:
        if speed_at(points, temperature) < lowest:
            raise ValueError(_("Too slow for a hot laptop: from {temperature} °C the fans must run at least "
                               "{speed}%.").format(temperature=temperature, speed=lowest))


def _format_error() -> ValueError:
    return ValueError(_("Expected firmware, or points such as 30:0,40:10,… (temperature in °C, then fan speed "
                        "in %)."))


def _number(text: str, suffix: str) -> int:
    text = text.strip().lower().removesuffix(suffix).strip()
    if not text.isdigit():
        raise _format_error()
    return int(text)


def parse(raw, size: int) -> Curve:
    """`firmware` or `TEMPERATURE:SPEED,…` (also asusctl's `30c:0%,…`), checked. Raises ValueError."""
    if isinstance(raw, Curve):
        check(raw, size)
        return raw
    text = str(raw).strip()
    if text.lower() == FIRMWARE_TEXT:
        return FIRMWARE
    points = []
    for item in text.split(","):
        temperature, sep, speed = item.partition(":")
        if not sep:
            raise _format_error()
        points.append((_number(temperature, "c"), _number(speed, "%")))
    curve = Curve(tuple(points))
    check(curve, size)
    return curve


def to_str(curve: Curve) -> str:
    if curve.firmware:
        return FIRMWARE_TEXT
    return ",".join(f"{temperature}:{speed}" for temperature, speed in curve.points)


def describe(curve: Curve | None) -> str:
    if curve is None:
        return _("Unknown")
    return _("Firmware curve") if curve.firmware else _("Custom curve")


def summary(curve: Curve | None) -> str:
    """The points for people, such as `30 °C 0% · 40 °C 10% · …`, or "" for the firmware curve."""
    if curve is None or curve.firmware:
        return ""
    return " · ".join(_("{temperature} °C {speed}%").format(temperature=temperature, speed=speed)
                      for temperature, speed in curve.points)


def percent_to_raw(percent: int, top: int = 255) -> int:
    """A speed in percent as the driver's 0–`top` value.

    Rounded up: asus-wmi hands the firmware 100 × raw / 255 rounded down, so this gives it the percent
    back exactly, and raw_to_percent() reads the same percent again.
    """
    return min(-(-percent * top // 100), top)


def raw_to_percent(raw: int, top: int = 255) -> int:
    return round(min(max(raw, 0), top) * 100 / top)
