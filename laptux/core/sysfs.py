"""Safe, testable access to sysfs, procfs and /etc (SPEC.md §8).

All hardware access goes through one `SysfsRoot`. Code writes the real absolute path
(`/sys/class/power_supply`) and resolves it through `path()`. Pointing the root at another
directory (a fixture, demo mode, unit tests) makes the whole program run against a recorded tree,
so contributors can work without owning the hardware.

The root comes from `LAPTUX_SYSFS_ROOT` for normal users. It is ignored when running as root, and
the privileged helper always uses the real `/` (SPEC.md §10, §13).
"""

from __future__ import annotations

import errno
import glob as _glob
import os
from collections.abc import Callable, Iterator
from contextlib import contextmanager

from .i18n import _

ENV_ROOT = "LAPTUX_SYSFS_ROOT"


class SysfsError(Exception):
    """A read or write that the kernel/firmware refused."""


def parse_bracket_list(text: str | None) -> tuple[list[str], str | None]:
    """Parse kernel lists such as "Fast [Standard] Long_Life"."""
    tokens: list[str] = []
    active = None
    for token in (text or "").split():
        if token.startswith("[") and token.endswith("]"):
            token = token[1:-1]
            active = token
        tokens.append(token)
    return tokens, active


def _rejected() -> SysfsError:
    return SysfsError(_("The firmware rejected this value. It may not be supported on this model."))


def _gone() -> SysfsError:
    return SysfsError(_("This setting is no longer available (driver unloaded?)."))


class SysfsRoot:
    """The directory that plays the role of `/` for every hardware read and write."""

    def __init__(self, root: str = "/"):
        self.root = os.path.abspath(root)

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"SysfsRoot({self.root!r})"

    @property
    def is_fake(self) -> bool:
        return self.root != "/"

    def path(self, virtual: str) -> str:
        """The real location of an absolute path such as /sys/class/leds."""
        if not self.is_fake:
            return virtual
        return os.path.join(self.root, virtual.lstrip("/"))

    def glob(self, pattern: str) -> list[str]:
        return sorted(_glob.glob(self.path(pattern)))

    def inside_sys(self, real_path: str) -> bool:
        """True when `real_path`, with every symlink resolved, stays inside this root's /sys."""
        sys_dir = os.path.realpath(self.path("/sys"))
        target = os.path.realpath(real_path)
        return target == sys_dir or target.startswith(sys_dir + os.sep)

    @staticmethod
    def exists(real_path: str | None) -> bool:
        if not real_path:
            return False
        return os.path.exists(real_path)

    @staticmethod
    def read(real_path: str | None, default: str | None = None) -> str | None:
        if not real_path:
            return default
        try:
            with open(real_path, encoding="utf-8", errors="replace") as handle:
                return handle.read().strip()
        except OSError:
            return default

    def read_int(self, real_path: str | None, default: int | None = None) -> int | None:
        value = self.read(real_path)
        if value is None:
            return default
        try:
            return int(value.split()[0])
        except (ValueError, IndexError):
            return default

    def _emulate_write(self, real_path: str, value: str) -> str:
        """Make a plain file in a recorded tree behave like the sysfs attribute it imitates."""
        current = self.read(real_path, "") or ""
        base = os.path.basename(real_path)
        if "[" in current:
            tokens, _active = parse_bracket_list(current)
            wanted = value.strip().replace(" ", "_")
            if wanted not in tokens:
                raise _rejected()
            return " ".join(f"[{t}]" if t == wanted else t for t in tokens)
        if base == "platform_profile":
            choices = (self.read(os.path.join(os.path.dirname(real_path), "platform_profile_choices"), "") or "").split()
            if choices and value not in choices:
                raise _rejected()
        if base == "brightness":
            maximum = self.read_int(os.path.join(os.path.dirname(real_path), "max_brightness"))
            if maximum is not None and not 0 <= int(value) <= maximum:
                raise _rejected()
        return value

    def write(self, real_path: str | None, value) -> None:
        # Features look their attribute up again on every write; None means it vanished.
        if not real_path:
            raise _gone()
        if _guard is not None:
            _guard(self, real_path)
        text = str(value)
        if self.is_fake:
            text = self._emulate_write(real_path, text)
        try:
            with open(real_path, "w", encoding="utf-8") as handle:
                handle.write(text)
        except PermissionError as exc:
            raise SysfsError(_("Permission denied. Administrator rights are required.")) from exc
        except OSError as exc:
            if exc.errno in (errno.EINVAL, errno.EOPNOTSUPP, errno.ENOTSUP):
                raise _rejected() from exc
            if exc.errno == errno.ENOENT:
                raise _gone() from exc
            raise SysfsError(f"{os.path.basename(real_path)}: {exc.strerror}") from exc


def initial_root(environ=None, euid: int | None = None) -> str:
    """The root a process starts with: LAPTUX_SYSFS_ROOT for normal users, always / for root."""
    environ = os.environ if environ is None else environ
    euid = os.geteuid() if euid is None else euid
    value = environ.get(ENV_ROOT, "")
    if euid == 0 or not value:
        return "/"
    return value


_current = SysfsRoot(initial_root())
_guard: Callable[[SysfsRoot, str], None] | None = None


@contextmanager
def guarded(check: Callable[[SysfsRoot, str], None]) -> Iterator[None]:
    """Run `check(root, path)` before every write in this block; it raises to refuse (the helper)."""
    global _guard
    previous, _guard = _guard, check
    try:
        yield
    finally:
        _guard = previous


# -- the process-wide root and its shortcuts --------------------------------------------------------
def current() -> SysfsRoot:
    return _current


def set_root(directory: str) -> None:
    global _current
    _current = SysfsRoot(directory)


def get_root() -> str:
    return _current.root


def is_fake() -> bool:
    return _current.is_fake


def path(virtual: str) -> str:
    return _current.path(virtual)


def glob(pattern: str) -> list[str]:
    return _current.glob(pattern)


def exists(real_path: str | None) -> bool:
    return _current.exists(real_path)


def read(real_path: str | None, default: str | None = None) -> str | None:
    return _current.read(real_path, default)


def read_int(real_path: str | None, default: int | None = None) -> int | None:
    return _current.read_int(real_path, default)


def write(real_path: str | None, value) -> None:
    _current.write(real_path, value)
