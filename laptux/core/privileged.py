"""Applying settings, with or without administrator rights.

Non-privileged features (power-profiles-daemon, UPower, gsettings, PipeWire)
are applied directly as the user. Privileged ones are applied by running the
helper through `pkexec`, which asks polkit for permission. When we are already
root, or in demo mode, the helper logic runs in-process.
"""

from __future__ import annotations

import os
import shutil
from collections.abc import Sequence

from . import paths, registry, state, sysfs
from .features import Feature
from .i18n import _

EXIT_OK = 0
EXIT_USAGE = 2
EXIT_INVALID = 3
EXIT_UNSUPPORTED = 4
EXIT_FAILED = 5
PKEXEC_DISMISSED = 126
PKEXEC_NOT_AUTHORIZED = 127


class PrivilegedError(Exception):
    pass


def is_root() -> bool:
    return os.geteuid() == 0


def needs_helper(feature: Feature) -> bool:
    return feature.privileged and not is_root() and not sysfs.is_fake()


def apply_local(feature: Feature, value) -> None:
    """Apply in this process (we are root, in demo mode, or the feature is unprivileged)."""
    feature.set(value)
    if feature.persist and feature.privileged and (is_root() or sysfs.is_fake()):
        state.remember(feature.id, feature.to_str(value))


def helper_command(*args: str) -> list[str]:
    pkexec = shutil.which("pkexec") or "/usr/bin/pkexec"
    return [pkexec, paths.HELPER, *args]


def _set_args() -> list[str]:
    # The helper must pick the same backends as this process (laptux.core.registry).
    return ["set", "--experimental"] if registry.experimental() else ["set"]


def set_command(feature: Feature, value) -> list[str]:
    return helper_command(*_set_args(), feature.id, feature.to_str(value))


def set_many_command(items: Sequence[tuple[Feature, object]]) -> list[str]:
    """One helper call (one password prompt) for several settings."""
    args: list[str] = []
    for feature, value in items:
        args += [feature.id, feature.to_str(value)]
    return helper_command(*_set_args(), *args)


def explain_exit(code: int, stderr: str) -> str:
    detail = (stderr or "").strip().splitlines()
    if code == PKEXEC_DISMISSED:
        return _("Authorization was cancelled.")
    if code == PKEXEC_NOT_AUTHORIZED and not detail:
        return _("Not authorized to change hardware settings.")
    if detail:
        return detail[-1].removeprefix("laptux-helper: ")
    return _("The helper failed with exit code {code}.").format(code=code)


def apply(feature: Feature, value) -> None:
    """Apply synchronously (used by the CLI)."""
    apply_many([(feature, value)])


def apply_many(items: Sequence[tuple[Feature, object]]) -> None:
    """Apply several settings in an order the kernel accepts (charge thresholds: start < stop).

    Remembered settings that a local write turns off (fan curves after a power mode set through
    power-profiles-daemon or asusd) are written again after it, in the same helper call. The helper does
    the same for what it writes itself.
    """
    by_id = {feature.id: (feature, value) for feature, value in items}
    values = {fid: value for fid, (_feature, value) in by_id.items()}
    try:
        registry.check_thresholds(values)
    except ValueError as exc:
        raise PrivilegedError(str(exc)) from exc
    ordered = [by_id[fid] for fid, _value in registry.write_order(values)]
    remote = [(f, v) for f, v in ordered if needs_helper(f)]
    local = [(f, v) for f, v in ordered if not needs_helper(f)]
    for feature, value in local:
        apply_local(feature, value)
    if local:
        for feature, value in registry.follow_ups({f.id for f, _v in local}, state.load()):
            if feature.id in by_id:
                continue
            if needs_helper(feature):
                remote.append((feature, value))
            else:
                apply_local(feature, value)
    if not remote:
        return
    import subprocess

    if not os.path.exists(paths.HELPER):
        raise PrivilegedError(_("The helper is not installed: {path}").format(path=paths.HELPER))
    proc = subprocess.run(set_many_command(remote), capture_output=True, text=True)
    if proc.returncode != 0:
        raise PrivilegedError(explain_exit(proc.returncode, proc.stderr))
