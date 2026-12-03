"""Graphics adapters: which GPU is which, and whether the discrete one is asleep.

Reading sysfs never wakes a sleeping GPU. `nvidia-smi` does, so telemetry is
only queried when the NVIDIA GPU is already awake.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from ...core import sysfs
from ...core.commands import output, which

VENDORS = {"0x10de": "NVIDIA", "0x1002": "AMD", "0x8086": "Intel"}
_PCI_IDS = ["/usr/share/hwdata/pci.ids", "/usr/share/misc/pci.ids", "/usr/share/pci.ids"]
_name_cache: dict[tuple[str, str], str] = {}


@dataclass
class GpuInfo:
    address: str
    vendor: str
    device_id: str
    name: str
    driver: str
    integrated: bool
    runtime_status: str  # active / suspended / unsupported / ...
    power_state: str     # D0 / D3hot / D3cold / ""

    @property
    def sleeping(self) -> bool:
        return self.runtime_status == "suspended" or self.power_state.startswith("D3")


@dataclass
class GpuTelemetry:
    temperature_c: float | None = None
    power_w: float | None = None
    utilization: float | None = None
    memory_used_mib: float | None = None
    memory_total_mib: float | None = None


def _lookup_name(vendor: str, device: str) -> str:
    key = (vendor, device)
    if key in _name_cache:
        return _name_cache[key]
    vendor_hex, device_hex = vendor.replace("0x", "").lower(), device.replace("0x", "").lower()
    name = ""
    for candidate in _PCI_IDS:
        real = sysfs.path(candidate)
        if not os.path.exists(real):
            continue
        in_vendor = False
        with open(real, encoding="utf-8", errors="replace") as handle:
            for line in handle:
                if line.startswith("#") or not line.strip():
                    continue
                if not line.startswith("\t"):
                    if in_vendor:
                        break
                    in_vendor = line.lower().startswith(vendor_hex + " ")
                elif in_vendor and not line.startswith("\t\t") and line.strip().lower().startswith(device_hex + " "):
                    name = line.strip()[len(device_hex):].strip()
                    break
        if name:
            break
    _name_cache[key] = name
    return name


def list_gpus() -> list[GpuInfo]:
    gpus = []
    for directory in sysfs.glob("/sys/bus/pci/devices/*"):
        pci_class = sysfs.read(os.path.join(directory, "class"), "") or ""
        if not pci_class.startswith(("0x0300", "0x0302", "0x0380")):
            continue
        vendor = sysfs.read(os.path.join(directory, "vendor"), "") or ""
        device_id = sysfs.read(os.path.join(directory, "device"), "") or ""
        driver_link = os.path.join(directory, "driver")
        driver = os.path.basename(os.readlink(driver_link)) if os.path.islink(driver_link) else ""
        vendor_name = VENDORS.get(vendor, vendor)
        model = _lookup_name(vendor, device_id)
        name = f"{vendor_name} {model}".strip() if model else f"{vendor_name} GPU ({device_id})"
        boot_vga = sysfs.read_int(os.path.join(directory, "boot_vga"))
        gpus.append(GpuInfo(
            address=os.path.basename(directory),
            vendor=vendor_name,
            device_id=device_id,
            name=name,
            driver=driver,
            integrated=boot_vga == 1 or vendor_name == "Intel",
            runtime_status=sysfs.read(os.path.join(directory, "power", "runtime_status"), "") or "",
            power_state=sysfs.read(os.path.join(directory, "power_state"), "") or "",
        ))
    gpus.sort(key=lambda g: (not g.integrated, g.address))
    return gpus


def nvidia_telemetry(gpu: GpuInfo) -> GpuTelemetry | None:
    if gpu.vendor != "NVIDIA" or gpu.driver != "nvidia" or gpu.sleeping or not which("nvidia-smi"):
        return None
    text = output(["nvidia-smi", f"--id={gpu.address.lower()}",
                   "--query-gpu=temperature.gpu,power.draw,utilization.gpu,memory.used,memory.total",
                   "--format=csv,noheader,nounits"], timeout=5)
    if not text:
        return None

    def number(value: str) -> float | None:
        try:
            return float(value.strip())
        except ValueError:
            return None

    parts = text.splitlines()[0].split(",")
    if len(parts) < 5:
        return None
    return GpuTelemetry(*(number(p) for p in parts[:5]))
