"""Which backend serves each feature on this machine (SPEC.md §8).

For every feature ID the registry tries the backends of the vendor plugins that match the laptop's
DMI first, then the generic backends, and uses the first one that is available.
"""

from __future__ import annotations

from ..backends import generic
from . import model, plugins
from .device import device_info
from .features import EXPERIMENTAL, Choice, Feature
from .i18n import _

FEATURE_IDS = model.FEATURE_IDS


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
    """devices.toml can hide a feature on models where it is known not to work."""
    return any(feature_id in entry.disable for entry in _models(feature_id))


def resolve(feature_id: str, experimental: bool = True) -> Feature | None:
    if disabled(feature_id):
        return None
    for backend in candidates(feature_id):
        feature = backend()
        if feature.tier == EXPERIMENTAL and not experimental:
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


def detect(experimental: bool = False) -> list[Feature]:
    """All features available on this machine, in display order."""
    found = []
    for feature_id in FEATURE_IDS:
        feature = resolve(feature_id, experimental)
        if feature is not None:
            found.append(feature)
    return found


def explain(feature_id: str) -> list[tuple[str, str]]:
    """(backend, status) for every candidate: for the Diagnostics page and `laptux report`."""
    rows = []
    chosen = False
    if disabled(feature_id):
        return [(backend().backend, "disabled for this model") for backend in candidates(feature_id)]
    for backend in candidates(feature_id):
        feature = backend()
        try:
            available = feature.available()
        except Exception as exc:  # noqa: BLE001
            rows.append((feature.backend, f"error: {exc}"))
            continue
        if available and not chosen:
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
    """The (ID, value) pairs in an order that the kernel accepts."""
    others = [(fid, value) for fid, value in values.items()
              if fid not in (model.START_THRESHOLD, model.END_THRESHOLD)]
    start, end = values.get(model.START_THRESHOLD), values.get(model.END_THRESHOLD)
    if start is None or end is None:
        pairs = [(fid, values[fid]) for fid in (model.START_THRESHOLD, model.END_THRESHOLD) if fid in values]
        return others + pairs
    feature = resolve(model.END_THRESHOLD)
    current_end = feature.get() if feature is not None else None
    if current_end is not None and start >= current_end:
        return others + [(model.END_THRESHOLD, end), (model.START_THRESHOLD, start)]
    return others + [(model.START_THRESHOLD, start), (model.END_THRESHOLD, end)]
