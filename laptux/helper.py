"""The privileged helper (runs as root through pkexec or the systemd service).

It only accepts a tiny, validated command set. It never takes file paths from
the caller: it resolves the feature by id, checks the value against what the
hardware advertises and lets the feature write its own fixed sysfs file.

    laptux-helper set <feature-id> <value> [<feature-id> <value> ...]
    laptux-helper restore [--wait SECONDS]
    laptux-helper set-restore on|off
"""

from __future__ import annotations

import os
import re
import sys
import time

from .core import registry, state, sysfs
from .core.commands import CommandError
from .core.features import FeatureError
from .core.privileged import EXIT_FAILED, EXIT_INVALID, EXIT_OK, EXIT_UNSUPPORTED, EXIT_USAGE

_ID_RE = re.compile(r"^[a-z_]+\.[a-z_]+$")
_VALUE_RE = re.compile(r"^[A-Za-z0-9_.:,+-]{1,64}$")


def _log(message: str) -> None:
    print(f"laptux-helper: {message}", file=sys.stderr)


def _usage() -> int:
    _log("usage: set <feature> <value> [<feature> <value> ...] | restore [--wait SECONDS] | set-restore on|off")
    return EXIT_USAGE


def cmd_set(pairs: list[tuple[str, str]]) -> int:
    parsed = {}
    for feature_id, raw in pairs:
        if not _ID_RE.match(feature_id) or feature_id not in registry.FEATURE_IDS:
            _log(f"unknown setting: {feature_id}")
            return EXIT_INVALID
        if feature_id in parsed:
            _log(f"{feature_id} given twice")
            return EXIT_INVALID
        if not _VALUE_RE.match(raw):
            _log("invalid value")
            return EXIT_INVALID
        feature = registry.resolve(feature_id)
        if feature is None:
            _log(f"{feature_id} is not supported on this machine")
            return EXIT_UNSUPPORTED
        if not feature.privileged:
            _log(f"{feature_id} does not need administrator rights; change it as your user")
            return EXIT_INVALID
        try:
            parsed[feature_id] = (feature, feature.parse(raw))
        except ValueError as exc:
            _log(str(exc))
            return EXIT_INVALID
    values = {fid: value for fid, (_feature, value) in parsed.items()}
    try:
        registry.check_thresholds(values)
    except ValueError as exc:
        _log(str(exc))
        return EXIT_INVALID
    for feature_id, value in registry.write_order(values):
        feature = parsed[feature_id][0]
        try:
            feature.set(value)
        except (sysfs.SysfsError, CommandError, FeatureError, OSError) as exc:
            _log(str(exc))
            return EXIT_FAILED
        if feature.persist:
            try:
                state.remember(feature.id, feature.to_str(value))
            except OSError as exc:
                _log(f"applied, but could not save the setting: {exc}")
    return EXIT_OK


def cmd_restore(wait: float = 0.0) -> int:
    data = state.load()
    if not data.get("restore", True) or not data["settings"]:
        return EXIT_OK
    pending = dict(data["settings"])
    deadline = time.monotonic() + max(wait, 0.0)
    status = EXIT_OK
    while pending:
        ready = {}
        for feature_id in list(pending):
            feature = registry.resolve(feature_id) if feature_id in registry.FEATURE_IDS else None
            if feature is None:
                continue  # driver may still be loading; retry until the deadline
            raw = pending.pop(feature_id)
            if not feature.privileged or not feature.persist:
                continue
            try:
                ready[feature_id] = (feature, raw, feature.parse(raw))
            except ValueError as exc:
                _log(f"could not restore {feature_id}: {exc}")
                status = EXIT_FAILED
        values = {fid: value for fid, (_f, _raw, value) in ready.items()}
        for feature_id, value in registry.write_order(values):
            feature, raw, _value = ready[feature_id]
            try:
                if feature.get() != value:
                    feature.set(value)
                    _log(f"restored {feature_id} = {raw}")
            except (sysfs.SysfsError, CommandError, FeatureError, OSError) as exc:
                _log(f"could not restore {feature_id}: {exc}")
                status = EXIT_FAILED
        if not pending or time.monotonic() >= deadline:
            break
        time.sleep(1.0)
    for feature_id in pending:
        _log(f"skipped {feature_id}: not available on this machine")
    return status


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if os.geteuid() != 0 and not sysfs.is_fake():
        _log("must be run as root (use pkexec)")
        return EXIT_USAGE
    if not args:
        return _usage()
    command, rest = args[0], args[1:]
    if command == "set" and rest and len(rest) % 2 == 0:
        return cmd_set(list(zip(rest[0::2], rest[1::2], strict=True)))
    if command == "restore":
        wait = 0.0
        if len(rest) == 2 and rest[0] == "--wait":
            try:
                wait = min(float(rest[1]), 120.0)
            except ValueError:
                return _usage()
        elif rest:
            return _usage()
        return cmd_restore(wait)
    if command == "set-restore" and len(rest) == 1 and rest[0] in ("on", "off"):
        state.set_restore(rest[0] == "on")
        return EXIT_OK
    return _usage()
