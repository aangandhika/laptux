"""Talking to asusd and supergfxd over the system bus with `busctl`, as the user.

Both daemons let members of the groups adm, sudo, users and wheel call them (their D-Bus policies), so
no password is needed. In demo mode no command runs: a small stand-in in the demo store answers with
what busctl would print, under `dbus:<bus name>:<member>` (for example `dbus:xyz.ljones.Asusd:
PlatformProfile` = `u 0`). A bus name without any key in the store is a daemon that does not answer.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass

from ...core import conflicts, sysfs
from ...core.commands import CommandError, DemoStore, run


@dataclass(frozen=True)
class Target:
    bus: str
    path: str
    interface: str
    unit: str  # the systemd unit of the daemon


#: asusctl 6.1 and newer (asusd/src/lib.rs, ctrl_platform.rs).
ASUSD = Target("xyz.ljones.Asusd", "/xyz/ljones", "xyz.ljones.Platform", "asusd.service")
#: asusd's fan curves, one set per power mode (asusd/src/ctrl_fancurves.rs, asusctl 6.1 and newer).
ASUSD_FAN_CURVES = Target("xyz.ljones.Asusd", "/xyz/ljones", "xyz.ljones.FanCurves", "asusd.service")
#: supergfxctl 5 (src/lib.rs, zbus_iface.rs).
SUPERGFXD = Target("org.supergfxctl.Daemon", "/org/supergfxctl/Gfx", "org.supergfxctl.Daemon", "supergfxd.service")

UNIT_DIRS = ("/etc/systemd/system", "/usr/lib/systemd/system", "/lib/systemd/system", "/usr/local/lib/systemd/system")


def _key(target: Target, member: str) -> str:
    return f"dbus:{target.bus}:{member}"


def demo_key(target: Target, member: str, *args: str) -> str:
    """The demo store key of a member, or of a method called with these arguments (`FanCurveData u 0`)."""
    return _key(target, " ".join((member, *args)))


def get_property(target: Target, name: str) -> str | None:
    """busctl's text for a property, such as `y 80`, or None when the daemon does not answer."""
    if sysfs.is_fake():
        value = DemoStore.get(_key(target, name))
        return None if value is None else str(value)
    try:
        return run(["busctl", "--system", "get-property", target.bus, target.path, target.interface, name],
                   timeout=3).stdout.strip()
    except CommandError:
        return None


def set_property(target: Target, name: str, signature: str, value) -> None:
    if sysfs.is_fake():
        if DemoStore.get(_key(target, name)) is None:
            raise CommandError(f"busctl: {target.bus} does not answer")
        DemoStore.set(_key(target, name), f"{signature} {value}")
        return
    run(["busctl", "--system", "set-property", target.bus, target.path, target.interface, name, signature,
         str(value)], timeout=10)


def call(target: Target, method: str, *args: str) -> str | None:
    """busctl's text for a method's answer, or None when the daemon does not answer."""
    if sysfs.is_fake():
        return DemoStore.get(_key(target, method))
    try:
        return run(["busctl", "--system", "call", target.bus, target.path, target.interface, method, *args],
                   timeout=10).stdout.strip()
    except CommandError:
        return None


def call_json(target: Target, method: str, *args: str) -> dict | None:
    """busctl's JSON answer to a method call, `{"type": signature, "data": [values]}`, or None.

    In demo mode the store's text for this method with these arguments, else for the method alone.
    """
    if sysfs.is_fake():
        text = DemoStore.get(demo_key(target, method, *args)) if args else None
        if text is None:
            text = DemoStore.get(_key(target, method))
    else:
        try:
            text = run(["busctl", "--system", "--json=short", "call", target.bus, target.path, target.interface,
                        method, *args], timeout=10).stdout
        except CommandError:
            return None
    try:
        data = json.loads(str(text)) if text is not None else None
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def call_or_fail(target: Target, method: str, *args: str) -> str:
    """Like call(), but raises CommandError. In demo mode `SetMode u N` also changes `Mode`."""
    if sysfs.is_fake():
        if DemoStore.get(_key(target, "Mode")) is None:
            raise CommandError(f"busctl: {target.bus} does not answer")
        if method == "SetMode" and len(args) == 2:
            DemoStore.set(_key(target, "Mode"), f"u {args[1]}")
        return str(DemoStore.get(_key(target, method), "u 4"))
    return run(["busctl", "--system", "call", target.bus, target.path, target.interface, method, *args],
               timeout=60).stdout.strip()


def number(text: str | None) -> int | None:
    """`u 3` or `y 80` -> the number."""
    parts = (text or "").split()
    if len(parts) == 2 and parts[1].isdigit():
        return int(parts[1])
    return None


def numbers(text: str | None) -> list[int]:
    """`au 3 0 1 2` -> [0, 1, 2]."""
    parts = (text or "").split()
    if len(parts) < 2 or not parts[0].startswith("a") or not parts[1].isdigit():
        return []
    values = [int(p) for p in parts[2:] if p.isdigit()]
    return values if len(values) == int(parts[1]) else []


def owns(target: Target) -> bool:
    """Is the daemon running or set to start at boot? Then its settings are not Laptux's to write directly."""
    if not sysfs.is_fake() and not any(os.path.exists(os.path.join(d, target.unit)) for d in UNIT_DIRS):
        return False  # not installed: no systemctl call
    if conflicts.unit_states((target.unit,))[target.unit] == "active":
        return True
    return conflicts.unit_states((target.unit,), "is-enabled")[target.unit] == "enabled"
