"""Vendor plugins (SPEC.md §9).

Every package `laptux/vendors/<id>/` (except names starting with `_`) is a plugin. It provides:

* `VENDOR`: a `Vendor` with the DMI `sys_vendor` values it matches, its kernel modules and the
  minimum kernel;
* `BACKENDS`: feature ID -> list of backend classes, tried before the generic ones;
* `WRITE_MANIFEST`: what the privileged helper may write for this vendor (`laptux.core.manifest`);
* optionally `LABELS`: feature ID -> {"title": ..., "subtitle": ..., "choices": {value: (label, description)}},
  the vendor's own wording, which replaces the generic one (for example "Conservation mode");
* optionally `DEVICES` (`laptux.core.devices`), `MODULES` (kernel module -> description),
  `describe_device(info)` and `checks(device, system, detected)` (a list of `laptux.core.doctor.Check`;
  give a check a `url` when the user should read more, and it also shows on the dashboard);
* optionally `DISABLE`: feature IDs hidden on every laptop of this vendor, for example a value the
  firmware derives from another one (`disable` in devices.toml does the same for single models);
* optionally `CAPTURE`: glob patterns of extra files for `laptux report --capture` (the driver's own
  attributes). Serial numbers, UUIDs, MAC addresses and debug files are still never read.

Plugins import only from `laptux.core` and `laptux.backends.generic`, never from another vendor.
Plugins are only loaded from the installed package directory, which the helper relies on.
"""

from __future__ import annotations

import importlib
import pkgutil
from dataclasses import dataclass
from types import ModuleType


@dataclass(frozen=True)
class Vendor:
    id: str
    name: str
    #: DMI `sys_vendor` values, compared case-insensitively as prefixes.
    sys_vendors: tuple[str, ...]
    modules: tuple[str, ...] = ()
    min_kernel: str | None = None

    def matches(self, sys_vendor: str) -> bool:
        value = sys_vendor.strip().casefold()
        return any(value.startswith(name.casefold()) for name in self.sys_vendors)


_cache: list[ModuleType] | None = None


def vendor_plugins() -> list[ModuleType]:
    """Every vendor plugin, imported once."""
    global _cache
    if _cache is None:
        package = importlib.import_module(__name__.rsplit(".", 2)[0] + ".vendors")
        plugins = []
        for info in sorted(pkgutil.iter_modules(package.__path__), key=lambda i: i.name):
            if info.name.startswith("_") or not info.ispkg:
                continue
            module = importlib.import_module(f"{package.__name__}.{info.name}")
            if isinstance(getattr(module, "VENDOR", None), Vendor):
                plugins.append(module)
        _cache = plugins
    return _cache


def matching(sys_vendor: str) -> list[ModuleType]:
    return [plugin for plugin in vendor_plugins() if plugin.VENDOR.matches(sys_vendor)]
