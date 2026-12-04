"""Write manifests (SPEC.md §9, §10): everything the privileged helper may write.

The helper never takes a path from its caller. For each feature ID, a manifest rule lists where the
attribute may live under /sys (glob patterns on the path the backend writes, before symlinks are
resolved) and what values are acceptable. The helper writes only what the generic manifest and the
manifests of the installed vendor plugins allow, and only paths whose real location stays in /sys.
"""

from __future__ import annotations

import fnmatch
import os
from dataclasses import dataclass

from . import curves, sysfs
from .i18n import _

ENUM, BOOL, INT, CURVE = "enum", "bool", "int", "curve"


@dataclass(frozen=True)
class WriteRule:
    feature_id: str
    #: Glob patterns of the attribute files, written as real absolute paths (/sys/...).
    paths: tuple[str, ...] = ()
    #: ENUM: one of the choices the hardware reports. BOOL: on/off. INT: whole number in [low, high].
    #: CURVE: a fan curve that passes laptux.core.curves.check(), its temperatures in [low, high] °C.
    values: str = ENUM
    low: int | None = None
    high: int | None = None
    #: External tools this feature may run (absolute system paths only, see laptux.core.commands).
    commands: tuple[str, ...] = ()


class ManifestError(Exception):
    """A write or a value that no manifest allows."""


def rules_for(feature_id: str) -> list[WriteRule]:
    from ..backends.generic import WRITE_MANIFEST as generic_rules
    from . import plugins

    rules = [rule for rule in generic_rules if rule.feature_id == feature_id]
    for plugin in plugins.vendor_plugins():
        rules += [rule for rule in getattr(plugin, "WRITE_MANIFEST", ()) if rule.feature_id == feature_id]
    return rules


def check_value(feature, value) -> None:
    """The value must fit the manifest rule and, for choices, what the hardware reports."""
    rules = rules_for(feature.id)
    if not rules:
        raise ManifestError(_("{id} cannot be changed by the helper.").format(id=feature.id))
    kinds = {rule.values for rule in rules}
    if BOOL in kinds and isinstance(value, bool):
        return
    if INT in kinds and isinstance(value, int) and not isinstance(value, bool):
        for rule in rules:
            if rule.values == INT and (rule.low is None or value >= rule.low) and (rule.high is None or value <= rule.high):
                return
        raise ManifestError(_("The value is out of range."))
    if CURVE in kinds and isinstance(value, curves.Curve):
        rule = next(rule for rule in rules if rule.values == CURVE)
        try:
            curves.check(value, feature.curve_size(), rule.low, rule.high)
        except ValueError as exc:
            raise ManifestError(str(exc)) from exc
        return
    if ENUM in kinds and isinstance(value, str):
        if value in [choice.value for choice in feature.choices()]:
            return
        raise ManifestError(_("The hardware does not offer this value."))
    raise ManifestError(_("The value is out of range."))


def _matches(path: str, pattern: str) -> bool:
    """Glob match where `*` stays inside one path segment, and `..` is never accepted."""
    parts, wanted = path.split("/"), pattern.split("/")
    if ".." in parts or len(parts) != len(wanted):
        return False
    return all(fnmatch.fnmatchcase(part, want) for part, want in zip(parts, wanted, strict=True))


def path_guard(feature_id: str):
    """A check for `sysfs.guarded()`: writes for this feature must match its rules and stay in /sys."""
    patterns = [pattern for rule in rules_for(feature_id) for pattern in rule.paths]

    def check(root: sysfs.SysfsRoot, real_path: str) -> None:
        virtual = "/" + os.path.relpath(real_path, root.root).replace(os.sep, "/") if root.is_fake else real_path
        if not any(_matches(virtual, pattern) for pattern in patterns):
            raise ManifestError(_("Refused to write {path}: not in the write manifest.").format(path=virtual))
        if not root.inside_sys(real_path):
            raise ManifestError(_("Refused to write {path}: it leads outside /sys.").format(path=virtual))

    return check


def allowed_commands(feature_id: str) -> set[str]:
    return {command for rule in rules_for(feature_id) for command in rule.commands}
