"""`laptux report`: what Laptux sees on this laptop (SPEC.md §11.4).

* `text()` and `as_dict()`: device (without serial numbers), drivers, vendor plugins, the backend of
  every feature and why the others are not used, sensors and checks.
* `capture(directory)`: a `.tar.gz` with an allow-list of sysfs files in the fixture format
  (`manifest.toml` + `tree.toml`), so a report from real hardware becomes a test fixture as it is.
  Serial numbers, UUIDs and MAC addresses are never read, and any that show up inside an allowed
  file are replaced.
"""

from __future__ import annotations

import datetime as _dt
import io
import os
import re
import tarfile

from .. import ISSUES, __version__
from ..backends.generic import firmware_attributes
from ..backends.generic.sensors import read_sensors
from . import doctor, fixtures, plugins, registry, sysfs
from .device import device_info, known_modules, system_info

# -- capture allow-list ----------------------------------------------------------------------------
DMI_FIELDS = ("sys_vendor", "product_name", "product_version", "product_family", "product_sku", "board_vendor",
              "board_name", "board_version", "bios_vendor", "bios_version", "bios_date", "bios_release",
              "ec_firmware_release", "chassis_type", "chassis_vendor")
SUPPLY_FIELDS = ("type", "scope", "present", "status", "online", "capacity", "capacity_level", "energy_now",
                 "energy_full", "energy_full_design", "charge_now", "charge_full", "charge_full_design",
                 "power_now", "current_now", "voltage_now", "voltage_min_design", "cycle_count", "manufacturer",
                 "model_name", "technology", "charge_types", "charge_behaviour", "charge_control_start_threshold",
                 "charge_control_end_threshold", "charge_start_threshold", "charge_stop_threshold")
PATTERNS = (
    [f"/sys/class/dmi/id/{field}" for field in DMI_FIELDS]
    + [f"/sys/class/power_supply/*/{field}" for field in SUPPLY_FIELDS]
    + ["/sys/firmware/acpi/platform_profile", "/sys/firmware/acpi/platform_profile_choices",
       "/sys/class/platform-profile/*/name", "/sys/class/platform-profile/*/profile",
       "/sys/class/platform-profile/*/choices",
       "/sys/class/leds/*::kbd_backlight/brightness", "/sys/class/leds/*::kbd_backlight/max_brightness",
       "/sys/class/hwmon/hwmon*/name", "/sys/class/hwmon/hwmon*/temp*_input", "/sys/class/hwmon/hwmon*/temp*_label",
       "/sys/class/hwmon/hwmon*/fan*_input", "/sys/class/hwmon/hwmon*/fan*_label",
       "/sys/class/hwmon/hwmon*/pwm[0-9]", "/sys/class/hwmon/hwmon*/pwm[0-9]_enable",
       "/sys/bus/pci/devices/*/class", "/sys/bus/pci/devices/*/vendor", "/sys/bus/pci/devices/*/device",
       "/sys/bus/pci/devices/*/boot_vga", "/sys/bus/pci/devices/*/power_state",
       "/sys/bus/pci/devices/*/power/runtime_status",
       "/proc/sys/kernel/osrelease"]
    # BIOS settings (PK-X01): never authentication/ and never a setting named like a secret, see collect().
    + ["/sys/class/firmware-attributes/*/attributes/pending_reboot"]
    + [f"/sys/class/firmware-attributes/*/attributes/*/{field}" for field in firmware_attributes.FIELDS]
)
#: Never read, whatever the pattern says.
SECRET_NAMES = {"serial", "serial_number", "product_serial", "board_serial", "chassis_serial", "product_uuid",
                "uuid", "address", "modalias", "uevent", "ec_set", "ec_get", "ec_dump"}
MAC = re.compile(r"\b[0-9a-fA-F]{2}(?:[:-][0-9a-fA-F]{2}){5}\b")
UUID = re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b")
MAX_BYTES = 16 * 1024


def scrub(text: str) -> str:
    return UUID.sub("<uuid removed>", MAC.sub("<mac removed>", text))


def _virtual(real_path: str) -> str:
    root = sysfs.current()
    if not root.is_fake:
        return real_path
    return "/" + os.path.relpath(real_path, root.root).replace(os.sep, "/")


def patterns() -> list[str]:
    """The generic allow-list plus the files every vendor plugin adds (`CAPTURE`)."""
    return list(PATTERNS) + [pattern for plugin in plugins.vendor_plugins() for pattern in getattr(plugin, "CAPTURE", ())]


def collect() -> tuple[dict, list, dict]:
    """(files, dirs, links) for the allow-listed part of this machine."""
    files: dict[str, str] = {}
    for pattern in patterns():
        for real in sysfs.glob(pattern):
            name = os.path.basename(real)
            if (name in SECRET_NAMES or "/debug/" in real or not os.path.isfile(real)
                    or firmware_attributes.secret_path(real)):
                continue
            try:
                with open(real, encoding="utf-8", errors="replace") as handle:
                    content = handle.read(MAX_BYTES)
            except OSError:
                continue  # some attributes need root or are write-only
            files[_virtual(real)] = scrub(content.strip())
    os_release = sysfs.read(sysfs.path("/etc/os-release"), "") or ""
    kept = [line for line in os_release.splitlines() if line.split("=")[0] in ("NAME", "PRETTY_NAME", "VERSION_ID", "ID")]
    if kept:
        files["/etc/os-release"] = "\n".join(kept)
    devices = sysfs.read(sysfs.path("/proc/bus/input/devices"), "") or ""
    names = [line for line in devices.splitlines() if line.startswith("N: Name=")]
    if names:
        files["/proc/bus/input/devices"] = "\n\n".join(names)
    dirs = [f"/sys/module/{module}" for module in sorted(known_modules())
            if os.path.isdir(sysfs.path(f"/sys/module/{module}"))]
    links = {}
    for device in sysfs.glob("/sys/bus/pci/devices/*"):
        driver = os.path.join(device, "driver")
        if _virtual(device + "/class") in files and os.path.islink(driver):
            name = os.path.basename(os.readlink(driver))
            links[_virtual(driver)] = f"/sys/bus/pci/drivers/{name}"
            dirs.append(f"/sys/bus/pci/drivers/{name}")
    return files, sorted(set(dirs)), links


def capture(directory: str, now: _dt.datetime | None = None) -> str:
    """Write the archive into `directory` and return its path."""
    now = now or _dt.datetime.now()
    dev, info = device_info(), system_info()
    matched = plugins.matching(dev.vendor)
    vendor = matched[0].VENDOR.id if matched else "generic"
    slug = re.sub(r"[^a-z0-9]+", "-", f"{dev.model}".lower()).strip("-") or "laptop"
    name = f"{slug}"
    files, dirs, links = collect()
    manifest = {"name": name, "description": f"{dev.display_name} ({dev.vendor})", "vendor": vendor,
                "synthetic": False, "source": f"laptux report --capture, Laptux {__version__}, {now:%Y-%m-%d}",
                "kernel": info.kernel}
    members = {
        f"{name}/manifest.toml": fixtures.dump_manifest(manifest),
        f"{name}/tree.toml": fixtures.dump_tree(files, dirs, links),
    }
    os.makedirs(directory, exist_ok=True)
    path = os.path.join(directory, f"laptux-capture-{name}-{now:%Y%m%d-%H%M%S}.tar.gz")
    with tarfile.open(path, "w:gz") as archive:
        for member, text in members.items():
            data = text.encode("utf-8")
            entry = tarfile.TarInfo(member)
            entry.size, entry.mode, entry.mtime = len(data), 0o644, int(now.timestamp())
            archive.addfile(entry, io.BytesIO(data))
    return path


# -- the report ------------------------------------------------------------------------------------
def as_dict() -> dict:
    dev, info = device_info(), system_info()
    features = []
    for feature_id in registry.FEATURE_IDS:
        candidates = registry.explain(feature_id)
        if not candidates:
            continue
        feature = registry.resolve(feature_id)
        value = None
        if feature is not None:
            try:
                value = feature.to_str(feature.get())
            except Exception as exc:  # noqa: BLE001 - a report must never fail because of one feature
                value = f"error: {exc}"
        features.append({"id": feature_id, "value": value, "backend": feature.backend if feature else None,
                         "tier": feature.tier if feature else None,
                         "candidates": [{"backend": b, "status": s} for b, s in candidates]})
    return {
        "laptux": __version__,
        "device": {k: v for k, v in dev.__dict__.items()} | {"model": dev.model, "series": dev.series},
        "system": {"os": info.os_name, "kernel": info.kernel, "desktop": info.desktop, "session": info.session_type,
                   "cpu": info.cpu, "threads": info.cpu_threads, "memory_gib": round(info.memory_gib, 1)},
        "drivers": info.modules,
        "vendor_plugins": [plugin.VENDOR.id for plugin in plugins.matching(dev.vendor)],
        "experimental_features": registry.experimental(),
        "model_notes": [note for plugin in plugins.matching(dev.vendor) if getattr(plugin, "DEVICES", None)
                        for device in plugin.DEVICES.devices_for(dev) for note in device.notes],
        "features": features,
        "sensors": [{"id": r.id, "label": r.label, "value": r.value, "unit": r.unit} for r in read_sensors()],
        "checks": [{"level": c.level, "title": c.title, "detail": c.detail, "url": c.url} for c in doctor.run_checks()],
    }


def text() -> str:
    data = as_dict()
    dev, system = data["device"], data["system"]
    lines = [
        f"Laptux {data['laptux']}  ({ISSUES})",
        f"Device: {dev['vendor']} | {dev['product_version']} | {dev['product_name']} | "
        f"BIOS {dev['bios_version']} ({dev['bios_date']}) | EC {dev['ec_version'] or '-'}",
        f"OS: {system['os']} | Kernel: {system['kernel']} | Desktop: {system['desktop']} ({system['session']})",
        f"CPU: {system['cpu']} | RAM: {system['memory_gib']:.1f} GiB",
        "Drivers: " + (", ".join(data["drivers"]) or "-"),
        "Vendor plugins: " + (", ".join(data["vendor_plugins"]) or "none (generic only)"),
        "Experimental features: " + ("on" if data["experimental_features"] else "off"),
        *[f"Note: {note}" for note in data["model_notes"]],
        "",
        "Features:",
    ]
    for feature in data["features"]:
        shown = feature["value"] if feature["backend"] else "not available"
        lines.append(f"  {feature['id']} = {shown}" + (f"  [{feature['backend']}]" if feature["backend"] else ""))
        for candidate in feature["candidates"]:
            if candidate["status"] != "used":
                lines.append(f"      {candidate['backend']}: {candidate['status']}")
    if data["sensors"]:
        lines += ["", "Sensors:"] + [f"  {s['label']}: {s['value']:.0f} {s['unit']}" for s in data["sensors"]]
    lines += ["", "Checks:"]
    for check in data["checks"]:
        lines.append(f"  [{check['level']}] {check['title']}" + (f" — {check['detail']}" if check["detail"] else "")
                     + (f" ({check['url']})" if check["url"] else ""))
    return "\n".join(lines)
