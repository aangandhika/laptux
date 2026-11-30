"""Applying settings, with or without administrator rights.

Non-privileged features (power-profiles-daemon, UPower, gsettings, PipeWire)
are applied directly as the user. Privileged ones are applied by running the
helper through `pkexec`, which asks polkit for permission. When we are already
root, or in demo mode, the helper logic runs in-process.
"""

from __future__ import annotations

import os
import shutil

from . import paths, state, sysfs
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


def set_command(feature: Feature, value) -> list[str]:
    return helper_command("set", feature.id, feature.to_str(value))


def explain_exit(code: int, stderr: str) -> str:
    detail = (stderr or "").strip().splitlines()
    if code == PKEXEC_DISMISSED:
        return _("Authorization was cancelled.")
    if code == PKEXEC_NOT_AUTHORIZED and not detail:
        return _("Not authorized to change hardware settings.")
    if detail:
        return detail[-1].removeprefix("lenovo-control-helper: ")
    return _("The helper failed with exit code {code}.").format(code=code)


def apply(feature: Feature, value) -> None:
    """Apply synchronously (used by the CLI)."""
    if not needs_helper(feature):
        apply_local(feature, value)
        return
    import subprocess

    if not os.path.exists(paths.HELPER):
        raise PrivilegedError(_("The helper is not installed: {path}").format(path=paths.HELPER))
    proc = subprocess.run(set_command(feature, value), capture_output=True, text=True)
    if proc.returncode != 0:
        raise PrivilegedError(explain_exit(proc.returncode, proc.stderr))
