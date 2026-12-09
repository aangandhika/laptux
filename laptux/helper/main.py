"""The privileged helper (SPEC.md §10).

    laptux-helper set [--experimental] <feature-id> <value> [<feature-id> <value> ...]
    laptux-helper restore [--wait SECONDS]
    laptux-helper set-restore on|off
    laptux-helper set-full-charge-off on|off
    laptux-helper shutdown

It runs as root through pkexec, the restore and shutdown services and the sleep hook. The rules:

* The caller passes feature IDs and values only, never a path. `--experimental` makes the helper pick
  backends the way the caller does when experimental features are on; it adds no path, because every
  backend of every tier is bound by the same write manifests.
* Restore never writes experimental settings: they are not persistent.
* `shutdown` (the stop command of laptux-shutdown.service) only lifts a limiting charging mode, only
  when the system powers off and "Charge to full while off" is on (laptux.core.offcharge). The next
  restore puts the mode back.
* Values are checked by the feature (against what the hardware reports) and by the write manifests
  of the generic backends and the installed vendor plugins (`laptux.core.manifest`).
* Every sysfs write must match the manifest rule of its feature, and its real location must stay
  inside /sys. Charge thresholds must keep start < stop.
* A write that turns remembered settings off in the firmware (the power mode turns asus-wmi fan curves
  off) is followed by writing those settings again (laptux.core.registry.follow_ups).
* The real / is always used: LAPTUX_SYSFS_ROOT and every other environment variable are ignored.
  The launcher runs Python with -I and loads code only from the installed, root-owned directory.
* External tools run only when the manifest lists them, from system directories, without a shell
  and with a clean environment.
"""

from __future__ import annotations

import os
import re
import sys
import time

from ..core import commands, manifest, offcharge, registry, state, sysfs
from ..core.commands import CommandError
from ..core.features import Feature, FeatureError
from ..core.privileged import EXIT_FAILED, EXIT_INVALID, EXIT_OK, EXIT_UNSUPPORTED, EXIT_USAGE

_ID_RE = re.compile(r"^[a-z_]+\.[a-z_]+$")
_VALUE_RE = re.compile(r"^[A-Za-z0-9_.:,+-]{1,64}$")
_WRITE_ERRORS = (sysfs.SysfsError, CommandError, FeatureError, OSError)


def _log(message: str) -> None:
    print(f"laptux-helper: {message}", file=sys.stderr)


def _usage() -> int:
    _log("usage: set [--experimental] <feature> <value> [<feature> <value> ...] | restore [--wait SECONDS] "
         "| set-restore on|off | set-full-charge-off on|off | shutdown")
    return EXIT_USAGE


def _write(feature: Feature, value) -> None:
    """Write through the feature, inside the limits of its write manifest."""
    with sysfs.guarded(manifest.path_guard(feature.id)), commands.trusted(manifest.allowed_commands(feature.id)):
        feature.set(value)


def cmd_set(pairs: list[tuple[str, str]]) -> int:
    parsed: dict[str, tuple[Feature, object]] = {}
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
            value = feature.parse(raw)
            manifest.check_value(feature, value)
        except (ValueError, manifest.ManifestError) as exc:
            _log(str(exc))
            return EXIT_INVALID
        parsed[feature_id] = (feature, value)
    values = {fid: value for fid, (_feature, value) in parsed.items()}
    try:
        registry.check_thresholds(values)
    except ValueError as exc:
        _log(str(exc))
        return EXIT_INVALID
    for feature_id, value in registry.write_order(values):
        feature = parsed[feature_id][0]
        try:
            _write(feature, value)
        except manifest.ManifestError as exc:
            _log(str(exc))
            return EXIT_INVALID
        except _WRITE_ERRORS as exc:
            _log(str(exc))
            return EXIT_FAILED
        if feature.persist:
            try:
                state.put_back([feature.id])  # the user's choice wins over a mode lifted at power off
                state.remember(feature.id, feature.to_str(value))
            except OSError as exc:
                _log(f"applied, but could not save the setting: {exc}")
    for feature, value in registry.follow_ups(set(parsed), state.load()):
        try:
            manifest.check_value(feature, value)
            _write(feature, value)
        except (manifest.ManifestError, *_WRITE_ERRORS) as exc:
            _log(f"could not apply {feature.id} again: {exc}")
    return EXIT_OK


def cmd_restore(wait: float = 0.0) -> int:
    registry.set_experimental(False)
    data = state.load()
    lifted = dict(data["lifted"])  # lifted at power off: always put back, even with restoring off
    pending = dict(data["settings"]) if data.get("restore", True) else {}
    pending.update(lifted)
    if not pending:
        return EXIT_OK
    deadline = time.monotonic() + max(wait, 0.0)
    status = EXIT_OK
    handled: list[str] = []  # tried: a lifted value is forgotten then, one never found is kept
    while pending:
        ready: dict[str, tuple[Feature, str, object]] = {}
        for feature_id in list(pending):
            feature = registry.resolve(feature_id) if feature_id in registry.FEATURE_IDS else None
            if feature is None:
                continue  # the driver may still be loading; retry until the deadline
            raw = pending.pop(feature_id)
            if not feature.privileged or not feature.persist:
                handled.append(feature_id)
                continue
            try:
                value = feature.parse(raw)
                manifest.check_value(feature, value)
            except (ValueError, manifest.ManifestError) as exc:
                _log(f"could not restore {feature_id}: {exc}")
                handled.append(feature_id)
                status = EXIT_FAILED
                continue
            ready[feature_id] = (feature, raw, value)
        values = {fid: value for fid, (_feature, _raw, value) in ready.items()}
        for feature_id, value in registry.write_order(values):
            feature, raw, _value = ready[feature_id]
            try:
                if registry.needs_write(feature, value):
                    _write(feature, value)
                    _log(f"restored {feature_id} = {raw}")
            except (manifest.ManifestError, *_WRITE_ERRORS) as exc:
                _log(f"could not restore {feature_id}: {exc}")
                status = EXIT_FAILED
            handled.append(feature_id)
        if not pending or time.monotonic() >= deadline:
            break
        time.sleep(1.0)
    for feature_id in pending:
        _log(f"skipped {feature_id}: not available on this machine")
    done = [feature_id for feature_id in handled if feature_id in lifted]
    if done:
        try:
            state.put_back(done)
        except OSError as exc:
            _log(f"could not update the saved settings: {exc}")
    return status


def cmd_shutdown(powering_off: bool | None = None) -> int:
    """Lift a limiting charging mode so the battery charges to full while the laptop is off."""
    registry.set_experimental(False)
    if not state.load().get("full_charge_off", False):
        return EXIT_OK
    if powering_off is None:
        with commands.trusted({"systemctl"}):
            powering_off = offcharge.powering_off()
    if not powering_off:
        return EXIT_OK  # a reboot keeps the mode
    feature = registry.resolve(offcharge.CHARGE_MODE)
    raw = offcharge.to_lift(feature)
    if feature is None or raw is None:
        return EXIT_OK
    try:
        value = feature.parse(offcharge.FULL)
        manifest.check_value(feature, value)
        state.lift(feature.id, raw)  # first: whatever happens next, the next start puts it back
        _write(feature, value)
    except (ValueError, manifest.ManifestError, *_WRITE_ERRORS) as exc:
        _log(f"could not lift {feature.id}: {exc}")
        return EXIT_FAILED
    _log(f"lifted {feature.id} ({raw}) to charge to full while off")
    return EXIT_OK


def main(argv: list[str] | None = None) -> int:
    if argv is None:
        # Started as a program: always the real system, whatever the environment says.
        sysfs.set_root("/")
    args = list(sys.argv[1:] if argv is None else argv)
    if os.geteuid() != 0 and not sysfs.is_fake():
        _log("must be run as root (use pkexec)")
        return EXIT_USAGE
    if not args:
        return _usage()
    command, rest = args[0], args[1:]
    if command == "set":
        experimental = bool(rest) and rest[0] == "--experimental"
        pairs = rest[1:] if experimental else rest
        if not pairs or len(pairs) % 2:
            return _usage()
        registry.set_experimental(experimental)
        return cmd_set(list(zip(pairs[0::2], pairs[1::2], strict=True)))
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
    if command == "set-full-charge-off" and len(rest) == 1 and rest[0] in ("on", "off"):
        state.set_full_charge_off(rest[0] == "on")
        return EXIT_OK
    if command == "shutdown" and not rest:
        return cmd_shutdown()
    return _usage()
