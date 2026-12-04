"""Gigabyte plugin: AERO, AORUS and Gigabyte Gaming laptops.

The official kernel has no driver for them (docs/research/gigabyte.md). The out-of-tree module
gigabyte-laptop-wmi adds a charge limit and fan modes, which Laptux offers as experimental settings
(`backends.py`); Laptux never installs it. Temperatures and fan speeds of its hwmon device use the generic
backends.

See docs/vendors/gigabyte.md.
"""

from __future__ import annotations

from ...core.manifest import ENUM, INT, WriteRule
from ...core.model import END_THRESHOLD
from ...core.plugins import Vendor
from .backends import ChargeLimit, FanMode, node_files
from .support import DEVICES, MODULES, checks, describe_device

VENDOR = Vendor(
    id="gigabyte",
    name="Gigabyte",
    sys_vendors=("GIGABYTE",),
    modules=("aorus_laptop", "gigabyte_laptop"),
)

__all__ = ["BACKENDS", "CAPTURE", "DEVICES", "MODULES", "VENDOR", "WRITE_MANIFEST", "checks", "describe_device"]

BACKENDS: dict[str, list] = {
    END_THRESHOLD: [ChargeLimit],
    "fan.mode": [FanMode],
}

# Only these three files of the module, at either node. Never debug_method, the fan curve, the custom
# fan speed or gpu_boost.
WRITE_MANIFEST: tuple[WriteRule, ...] = (
    WriteRule(END_THRESHOLD, node_files("charge_mode", "charge_limit"), INT, 60, 100),
    WriteRule("fan.mode", node_files("fan_mode"), ENUM),
)

#: Extra files for `laptux report --capture`: what the backends read, where they read it.
CAPTURE: tuple[str, ...] = node_files("charge_mode", "charge_limit", "fan_mode")
