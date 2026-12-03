"""Demo mode: run the app on a recorded laptop (SPEC.md §11.5).

`--demo` / `--demo-profile NAME` picks one of the fixtures in `tests/fixtures/sysfs/` (installed
under the data directory) and points `SysfsRoot` at a private, writable copy of it, so nothing on
the computer changes. The unit tests use the same fixtures.
"""

from __future__ import annotations

import os

from . import fixtures, sysfs

PROFILES: dict[str, fixtures.Fixture] = fixtures.available()
DEFAULT_PROFILE = "ideapad-gaming-3"


def build(profile: str, destination: str) -> str:
    """Write the tree of `profile` into `destination` (replacing it)."""
    if profile not in PROFILES:
        raise KeyError(profile)
    return fixtures.build(PROFILES[profile], destination)


def cache_dir(profile: str) -> str:
    base = os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache")
    return os.path.join(base, "laptux", "demo", profile)


def activate(profile: str, reset: bool = False) -> str:
    """Build (if needed) the persistent demo tree for `profile` and switch sysfs to it."""
    directory = cache_dir(profile)
    if reset or not os.path.isdir(directory):
        build(profile, directory)
    sysfs.set_root(directory)
    return directory
