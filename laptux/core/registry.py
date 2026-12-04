"""Which backend serves each feature on this machine (SPEC.md §8).

For every feature ID the registry tries the backends of the vendor plugins that match the laptop's
DMI first, then the generic backends, and uses the first one that is available.

Backends of tier `experimental` are skipped unless experimental features are on (SPEC.md §9). That
choice is made once per process: the GUI and the CLI take it from the user's preferences
(`laptux.core.prefs`), the helper from its `--experimental` option. Every part of one process
therefore picks the same backend for an ID.
"""

from __future__ import annotations

from ..backends import generic
from . import model, plugins
from .device import device_info
from .features import EXPERIMENTAL, Choice, Feature
from .i18n import _

FEATURE_IDS = model.FEATURE_IDS
REAPPLY_AFTER = model.REAPPLY_AFTER

_experimental = False


def set_experimental(enabled: bool) -> None:
    """Turn experimental backends on or off for this process."""
    global _experimental
    _experimental = bool(enabled)


def experimental() -> bool:
    return _experimental


def _wanted(value: bool | None) -> bool:
    return _experimental if value is None else value


def candidates(feature_id: str) -> list[type[Feature]]:
    """Backends for this ID, matching vendors first, then generic."""
    found: list[type[Feature]] = []
    for plugin in plugins.matching(device_info().vendor):
        found.extend(plugin.BACKENDS.get(feature_id, []))
    found.extend(generic.BACKENDS.get(feature_id, []))
    return found


def apply_labels(feature: Feature, labels: dict) -> Feature:
    """Use a vendor's own wording for this feature (SPEC.md §9: label overrides)."""
    if "title" in labels:
        feature.title = labels["title"]
    if "subtitle" in labels:
        feature.subtitle = labels["subtitle"]
    names = labels.get("choices")
    if names:
        base = feature.choices

        def choices() -> list[Choice]:
            return [Choice(c.value, *names[c.value]) if c.value in names else c for c in base()]

        feature.choices = choices  # type: ignore[method-assign]
    return feature


def _models(feature_id: str):
    """devices.toml entries of the matching vendors for this laptop."""
    info = device_info()
    for plugin in plugins.matching(info.vendor):
        data = getattr(plugin, "DEVICES", None)
        if data is not None:
            yield from data.devices_for(info)


def disabled(feature_id: str) -> bool:
    """A vendor plugin (`DISABLE`) or devices.toml (per model) can hide a feature where it does not work."""
    if any(feature_id in getattr(plugin, "DISABLE", ()) for plugin in plugins.matching(device_info().vendor)):
        return True
    return any(feature_id in entry.disable for entry in _models(feature_id))


def resolve(feature_id: str, experimental: bool | None = None) -> Feature | None:
    """The backend this laptop uses for `feature_id`, or None. `experimental` overrides the process setting."""
    if disabled(feature_id):
        return None
    allow_experimental = _wanted(experimental)
    for backend in candidates(feature_id):
        feature = backend()
        if feature.tier == EXPERIMENTAL and not allow_experimental:
            continue
        try:
            if not feature.available():
                continue
        except Exception:  # noqa: BLE001 - a misbehaving backend must not break detection
            continue
        for plugin in plugins.matching(device_info().vendor):
            labels = getattr(plugin, "LABELS", {}).get(feature_id)
            if labels:
                apply_labels(feature, labels)
        for entry in _models(feature_id):
            if feature_id in entry.labels:
                apply_labels(feature, entry.labels[feature_id])
        return feature
    return None


def choice_label(feature: Feature | None, value: str, default: str) -> str:
    """The label this laptop uses for one choice, e.g. "Conservation mode" or "Long life"."""
    if feature is not None:
        for choice in feature.choices():
            if choice.value == value:
                return choice.label
    return default


def detect(experimental: bool | None = None) -> list[Feature]:
    """All features available on this machine, in display order."""
    found = []
    for feature_id in FEATURE_IDS:
        feature = resolve(feature_id, experimental)
        if feature is not None:
            found.append(feature)
    return found


def explain(feature_id: str, experimental: bool | None = None) -> list[tuple[str, str]]:
    """(backend, status) for every candidate: for the Diagnostics page and `laptux report`."""
    rows = []
    chosen = False
    allow_experimental = _wanted(experimental)
    if disabled(feature_id):
        return [(backend().backend, "disabled for this model") for backend in candidates(feature_id)]
    for backend in candidates(feature_id):
        feature = backend()
        try:
            available = feature.available()
        except Exception as exc:  # noqa: BLE001
            rows.append((feature.backend, f"error: {exc}"))
            continue
        if available and feature.tier == EXPERIMENTAL and not allow_experimental:
            rows.append((feature.backend, "experimental, turned off"))
        elif available and not chosen:
            rows.append((feature.backend, "used"))
            chosen = True
        elif available:
            rows.append((feature.backend, "available, not used"))
        else:
            rows.append((feature.backend, "not available"))
    return rows


# -- charge thresholds: the kernel rejects start >= stop, so both are written in a safe order --------
def check_thresholds(values: dict) -> None:
    """Raise ValueError when the requested thresholds would give start >= stop."""
    if model.START_THRESHOLD not in values and model.END_THRESHOLD not in values:
        return
    start = values.get(model.START_THRESHOLD)
    end = values.get(model.END_THRESHOLD)
    if start is None and model.END_THRESHOLD in values:
        feature = resolve(model.START_THRESHOLD)
        start = feature.get() if feature is not None else None
    if end is None and model.START_THRESHOLD in values:
        feature = resolve(model.END_THRESHOLD)
        end = feature.get() if feature is not None else None
    if start is not None and end is not None and start >= end:
        raise ValueError(_("The start threshold must be lower than the stop threshold."))


def write_order(values: dict) -> list[tuple[str, object]]:
    """The (ID, value) pairs in an order that the kernel accepts.

    Settings that another write turns off (model.REAPPLY_AFTER, such as fan curves after the power mode)
    come last.
    """
    later = {fid for ids in model.REAPPLY_AFTER.values() for fid in ids}
    thresholds = (model.START_THRESHOLD, model.END_THRESHOLD)
    others = [(fid, value) for fid, value in values.items() if fid not in thresholds and fid not in later]
    last = [(fid, value) for fid, value in values.items() if fid in later]
    start, end = values.get(model.START_THRESHOLD), values.get(model.END_THRESHOLD)
    if start is None or end is None:
        pairs = [(fid, values[fid]) for fid in thresholds if fid in values]
        return others + pairs + last
    feature = resolve(model.END_THRESHOLD)
    current_end = feature.get() if feature is not None else None
    if current_end is not None and start >= current_end:
        return others + [(model.END_THRESHOLD, end), (model.START_THRESHOLD, start)] + last
    return others + [(model.START_THRESHOLD, start), (model.END_THRESHOLD, end)] + last


def needs_write(feature: Feature, value) -> bool:
    """Restoring `value`: does it have to be written? (Not when the hardware already has it.)"""
    if feature.write_again(value):
        return True
    try:
        return feature.get() != value
    except Exception:  # noqa: BLE001 - unreadable: write it
        return True


def follow_ups(written, data: dict) -> list[tuple[Feature, object]]:
    """The remembered settings that the writes of `written` (IDs) turned off, to write again after them.

    `data` is state.json (laptux.core.state.load()). Only persistent settings of the helper are taken, only
    when restoring is on, and never one of `written` itself (SPEC.md §16: fan curves after a power mode).
    """
    if not data.get("restore", True):
        return []
    found: list[tuple[Feature, object]] = []
    for key in written:
        for feature_id in REAPPLY_AFTER.get(key, ()):
            raw = data["settings"].get(feature_id)
            if raw is None or feature_id in written or any(f.id == feature_id for f, _value in found):
                continue
            feature = resolve(feature_id)
            if feature is None or not feature.persist or not feature.privileged:
                continue
            try:
                value = feature.parse(raw)
            except ValueError:
                continue
            if needs_write(feature, value):
                found.append((feature, value))
    return found
