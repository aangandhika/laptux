"""Gigabyte plugin: AERO, AORUS and Gigabyte Gaming laptops.

The official kernel has no driver for them (docs/research/gigabyte.md). The out-of-tree module
gigabyte-laptop-wmi adds a charge limit and fan modes; Laptux never installs it. Temperatures and fan
speeds of its hwmon device use the generic backends.

See docs/vendors/gigabyte.md.
"""

from __future__ import annotations

from ...core.manifest import WriteRule
from ...core.plugins import Vendor
from .support import DEVICES, MODULES, checks, describe_device

VENDOR = Vendor(
    id="gigabyte",
    name="Gigabyte",
    sys_vendors=("GIGABYTE",),
    modules=("aorus_laptop", "gigabyte_laptop"),
)

__all__ = ["BACKENDS", "DEVICES", "MODULES", "VENDOR", "WRITE_MANIFEST", "checks", "describe_device"]

BACKENDS: dict[str, list] = {}

WRITE_MANIFEST: tuple[WriteRule, ...] = ()
