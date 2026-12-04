"""Settings of the `huawei-wmi` platform device."""

from __future__ import annotations

from ...core import sysfs

PLATFORM = "/sys/devices/platform/huawei-wmi"


def platform_attr(name: str) -> str | None:
    candidate = sysfs.path(f"{PLATFORM}/{name}")
    return candidate if sysfs.exists(candidate) else None

