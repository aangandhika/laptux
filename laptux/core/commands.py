"""Running external tools (busctl, gsettings, wpctl, prime-select, ...).

In demo mode no external command is ever executed: the features that would
call one read and write a small JSON file inside the fake tree instead.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager

from . import sysfs

_EXTRA_PATH = ["/usr/local/sbin", "/usr/local/bin", "/usr/sbin", "/usr/bin", "/sbin", "/bin"]
# The privileged helper only runs tools from root-owned system directories (SPEC.md §10).
_SYSTEM_PATH = ["/usr/sbin", "/usr/bin", "/sbin", "/bin"]
_trusted: set[str] | None = None  # None: normal mode; a set: helper mode, only these tool names


class CommandError(Exception):
    pass


def which(name: str) -> str | None:
    if _trusted is not None:
        return shutil.which(name, path=os.pathsep.join(_SYSTEM_PATH)) if "/" not in name else None
    found = shutil.which(name)
    if found:
        return found
    return shutil.which(name, path=os.pathsep.join(_EXTRA_PATH))


@contextmanager
def trusted(tools: set[str]) -> Iterator[None]:
    """Helper mode: run only these tools, found in system directories, with a clean environment."""
    global _trusted
    previous, _trusted = _trusted, set(tools)
    try:
        yield
    finally:
        _trusted = previous


def run(argv: list[str], timeout: float = 10.0, check: bool = True) -> subprocess.CompletedProcess:
    if sysfs.is_fake():
        raise CommandError("external commands are disabled in demo mode")
    if _trusted is not None and argv[0] not in _trusted:
        raise CommandError(f"{argv[0]}: not allowed for this setting")
    exe = which(argv[0])
    if not exe:
        raise CommandError(f"{argv[0]}: not installed")
    if _trusted is not None:
        env = {"PATH": os.pathsep.join(_SYSTEM_PATH), "LC_ALL": "C"}
    else:
        env = dict(os.environ)
        env["LC_ALL"] = "C"  # stable, parseable output
    try:
        proc = subprocess.run(
            [exe, *argv[1:]],
            capture_output=True,
            text=True,
            timeout=timeout,
            env=env,
            stdin=subprocess.DEVNULL,
        )
    except subprocess.TimeoutExpired as exc:
        raise CommandError(f"{argv[0]}: timed out") from exc
    except OSError as exc:
        raise CommandError(f"{argv[0]}: {exc.strerror}") from exc
    if check and proc.returncode != 0:
        message = (proc.stderr or proc.stdout or "").strip().splitlines()
        raise CommandError(f"{argv[0]}: {message[-1] if message else f'exit code {proc.returncode}'}")
    return proc


def output(argv: list[str], timeout: float = 10.0) -> str | None:
    """Return stdout of a successful command, or None."""
    try:
        return run(argv, timeout=timeout).stdout.strip()
    except CommandError:
        return None


class DemoStore:
    """Key/value file standing in for D-Bus services and CLIs in demo mode."""

    @staticmethod
    def _file() -> str:
        return sysfs.path("/demo/state.json")

    @classmethod
    def load(cls) -> dict:
        try:
            with open(cls._file(), encoding="utf-8") as handle:
                return json.load(handle)
        except (OSError, ValueError):
            return {}

    @classmethod
    def has(cls, key: str) -> bool:
        return key in cls.load()

    @classmethod
    def get(cls, key: str, default=None):
        return cls.load().get(key, default)

    @classmethod
    def set(cls, key: str, value) -> None:
        data = cls.load()
        data[key] = value
        os.makedirs(os.path.dirname(cls._file()), exist_ok=True)
        with open(cls._file(), "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2, sort_keys=True)
