"""Safe, testable access to sysfs/procfs.

Every path in the code base is written as the real absolute path
(`/sys/class/power_supply`) and resolved through `path()`. Pointing the root at
another directory (demo mode, unit tests) makes the whole tool run against a
fake tree, so contributors can work without owning the hardware.
"""

from __future__ import annotations

import errno
import glob as _glob
import os

from .i18n import _


class SysfsError(Exception):
    """A read or write that the kernel/firmware refused."""


_root = "/"


def set_root(directory: str) -> None:
    global _root
    _root = os.path.abspath(directory)


def get_root() -> str:
    return _root


def is_fake() -> bool:
    return _root != "/"


def path(virtual: str) -> str:
    if _root == "/":
        return virtual
    return os.path.join(_root, virtual.lstrip("/"))


def glob(pattern: str) -> list[str]:
    return sorted(_glob.glob(path(pattern)))


def exists(real_path: str | None) -> bool:
    if not real_path:
        return False
    return os.path.exists(real_path)


def read(real_path: str | None, default: str | None = None) -> str | None:
    if not real_path:
        return default
    try:
        with open(real_path, encoding="utf-8", errors="replace") as handle:
            return handle.read().strip()
    except OSError:
        return default


def read_int(real_path: str | None, default: int | None = None) -> int | None:
    value = read(real_path)
    if value is None:
        return default
    try:
        return int(value.split()[0])
    except (ValueError, IndexError):
        return default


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


def _emulate_write(real_path: str, value: str) -> str:
    """Make a plain file in a fake tree behave like the sysfs attribute it imitates."""
    current = read(real_path, "") or ""
    base = os.path.basename(real_path)
    if "[" in current:
        tokens, _active = parse_bracket_list(current)
        wanted = value.strip().replace(" ", "_")
        if wanted not in tokens:
            raise _rejected()
        return " ".join(f"[{t}]" if t == wanted else t for t in tokens)
    if base == "platform_profile":
        choices = (read(os.path.join(os.path.dirname(real_path), "platform_profile_choices"), "") or "").split()
        if choices and value not in choices:
            raise _rejected()
    if base == "brightness":
        maximum = read_int(os.path.join(os.path.dirname(real_path), "max_brightness"))
        if maximum is not None and not 0 <= int(value) <= maximum:
            raise _rejected()
    return value


def _gone() -> SysfsError:
    return SysfsError(_("This setting is no longer available (driver unloaded?)."))


def write(real_path: str | None, value) -> None:
    # Features look their attribute up again on every write; None means it vanished.
    if not real_path:
        raise _gone()
    text = str(value)
    if is_fake():
        text = _emulate_write(real_path, text)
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
