"""Per-model data of a vendor plugin: `laptux/vendors/<id>/devices.toml` (SPEC.md §9).

Contributors add models without writing Python. A file has two kinds of tables:

    [[series]]                     # a product line, shown in diagnostics
    id = "legion"
    label = "Legion"
    keywords = ["legion"]          # found in DMI product_name, product_version or product_family

    [[device]]                     # one model, or several with glob patterns
    name = "IdeaPad Gaming 3 15ACH6"
    match = { product_version = "IdeaPad Gaming 3 15ACH6" }   # product_name, product_version,
                                                               # product_family, board_name
    notes = ["Shown in diagnostics and reports."]
    disable = ["fan.mode"]         # feature IDs to hide on this model
    [device.labels."power.profile"] # wording for this model, like LABELS in the plugin
    subtitle = "..."
    choices.performance = ["G-Mode", "Description of this choice."]

Patterns are shell-style globs, compared case-insensitively. A field may also take a list of
patterns, any of which may match (`product_name = ["Dell G15*", "G3 *"]`). Notes and labels are
translated: the string extractor reads them (tools/extract_strings.py).
"""

from __future__ import annotations

import fnmatch
import tomllib
from dataclasses import dataclass, field

MATCH_FIELDS = ("product_name", "product_version", "product_family", "board_name")


@dataclass(frozen=True)
class Series:
    id: str
    label: str
    keywords: tuple[str, ...]


@dataclass(frozen=True)
class Device:
    name: str
    match: dict
    notes: tuple[str, ...] = ()
    disable: tuple[str, ...] = ()
    labels: dict = field(default_factory=dict)

    def matches(self, info) -> bool:
        if not self.match:
            return False
        for key, wanted in self.match.items():
            value = str(getattr(info, key, "") or "").strip().casefold()
            patterns = wanted if isinstance(wanted, (list, tuple)) else (wanted,)
            if not any(fnmatch.fnmatchcase(value, str(pattern).casefold()) for pattern in patterns):
                return False
        return True


@dataclass(frozen=True)
class DeviceData:
    series: tuple[Series, ...] = ()
    devices: tuple[Device, ...] = ()

    def series_of(self, info) -> Series | None:
        text = f"{info.product_name} {info.product_version} {info.product_family}".casefold()
        return next((s for s in self.series if any(k.casefold() in text for k in s.keywords)), None)

    def devices_for(self, info) -> list[Device]:
        return [device for device in self.devices if device.matches(info)]


def parse(data: dict) -> DeviceData:
    series = tuple(Series(s["id"], s["label"], tuple(s.get("keywords", [s["id"]]))) for s in data.get("series", []))
    devices = []
    for entry in data.get("device", []):
        unknown = set(entry.get("match", {})) - set(MATCH_FIELDS)
        if unknown:
            raise ValueError(f"devices.toml: unknown match field(s) {sorted(unknown)} in {entry.get('name')!r}")
        devices.append(Device(entry["name"], dict(entry.get("match", {})), tuple(entry.get("notes", [])),
                              tuple(entry.get("disable", [])), dict(entry.get("labels", {}))))
    return DeviceData(series, tuple(devices))


def load(path) -> DeviceData:
    with open(path, "rb") as handle:
        return parse(tomllib.load(handle))
