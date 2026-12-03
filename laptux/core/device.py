"""What machine are we running on?"""

from __future__ import annotations

import os
import platform
from dataclasses import dataclass, field

from . import sysfs
from .i18n import _

_DMI = "/sys/class/dmi/id"
PLACEHOLDERS = {"", "none", "default string", "not applicable", "to be filled by o.e.m.", "system product name"}

# Kernel modules worth reporting, with a short description. Vendor plugins add their own (MODULES).
GENERIC_MODULES = {
    "amd_pmf": "AMD Platform Management Framework",
    "nvidia": "NVIDIA proprietary driver",
    "nouveau": "Nouveau (open NVIDIA driver)",
    "amdgpu": "AMD GPU driver",
    "i915": "Intel GPU driver",
    "xe": "Intel Xe GPU driver",
    "acpi_call": "acpi_call (raw ACPI access, not needed)",
}


def known_modules() -> dict[str, str]:
    from . import plugins

    found: dict[str, str] = {}
    for plugin in plugins.vendor_plugins():
        found.update(getattr(plugin, "MODULES", {}))
    found.update(GENERIC_MODULES)
    return found


@dataclass
class DeviceInfo:
    vendor: str = ""
    product_name: str = ""
    product_version: str = ""
    product_family: str = ""
    bios_version: str = ""
    bios_date: str = ""
    ec_version: str = ""
    board_name: str = ""

    def _described(self) -> dict:
        """What the matching vendor plugin says about this laptop (model name, machine type, series)."""
        from . import plugins

        for plugin in plugins.matching(self.vendor):
            describe = getattr(plugin, "describe_device", None)
            if describe is not None:
                return describe(self) or {}
        return {}

    @property
    def vendor_id(self) -> str:
        from . import plugins

        found = plugins.matching(self.vendor)
        return found[0].VENDOR.id if found else ""

    @property
    def model(self) -> str:
        described = self._described().get("model")
        if described:
            return described
        for candidate in (self.product_name, self.product_version):
            if candidate.strip().lower() not in PLACEHOLDERS:
                return candidate.strip()
        return _("Unknown device")

    @property
    def machine_type(self) -> str:
        return self._described().get("machine_type", "")

    @property
    def series(self) -> str:
        return self._described().get("series", "")

    @property
    def display_name(self) -> str:
        return self._described().get("display_name") or self.model


def device_info() -> DeviceInfo:
    def dmi(name: str) -> str:
        return sysfs.read(sysfs.path(f"{_DMI}/{name}"), "") or ""

    return DeviceInfo(
        vendor=dmi("sys_vendor"),
        product_name=dmi("product_name"),
        product_version=dmi("product_version"),
        product_family=dmi("product_family"),
        bios_version=dmi("bios_version"),
        bios_date=dmi("bios_date"),
        ec_version=dmi("ec_firmware_release"),
        board_name=dmi("board_name"),
    )


@dataclass
class SystemInfo:
    os_name: str = ""
    kernel: str = ""
    cpu: str = ""
    cpu_threads: int = 0
    memory_gib: float = 0.0
    desktop: str = ""
    session_type: str = ""
    modules: dict = field(default_factory=dict)

    @property
    def kernel_version(self) -> tuple[int, int]:
        try:
            major, minor = self.kernel.split("-")[0].split(".")[:2]
            return int(major), int(minor)
        except ValueError:
            return (0, 0)


def loaded_modules() -> dict[str, str]:
    return {name: desc for name, desc in known_modules().items() if os.path.isdir(sysfs.path(f"/sys/module/{name}"))}


def system_info() -> SystemInfo:
    info = SystemInfo()
    os_release = sysfs.read(sysfs.path("/etc/os-release"), "") or sysfs.read(sysfs.path("/usr/lib/os-release"), "") or ""
    values = {}
    for line in os_release.splitlines():
        if "=" in line:
            key, _sep, value = line.partition("=")
            values[key.strip()] = value.strip().strip('"')
    info.os_name = values.get("PRETTY_NAME") or values.get("NAME") or platform.system()
    info.kernel = sysfs.read(sysfs.path("/proc/sys/kernel/osrelease"), "") or platform.release()

    cpuinfo = sysfs.read(sysfs.path("/proc/cpuinfo"), "") or ""
    for line in cpuinfo.splitlines():
        if line.startswith("model name") and not info.cpu:
            info.cpu = line.split(":", 1)[1].strip()
        if line.startswith("processor"):
            info.cpu_threads += 1

    meminfo = sysfs.read(sysfs.path("/proc/meminfo"), "") or ""
    for line in meminfo.splitlines():
        if line.startswith("MemTotal:"):
            try:
                info.memory_gib = int(line.split()[1]) / 1024 / 1024
            except (IndexError, ValueError):
                pass
            break

    info.desktop = os.environ.get("XDG_CURRENT_DESKTOP", "")
    info.session_type = os.environ.get("XDG_SESSION_TYPE", "")
    info.modules = loaded_modules()
    return info
