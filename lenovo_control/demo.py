"""Fake sysfs trees that imitate real laptops.

Used by the unit tests and by `--demo PROFILE` so that anyone can run, test and
develop the app (including the GUI) without owning the hardware. The values are
modelled on real machines but are not measurements from them.
"""

from __future__ import annotations

import json
import os
import shutil

from . import sysfs

_CPU_BLOCK = "processor\t: {n}\nvendor_id\t: {vendor}\nmodel name\t: {cpu}\n\n"
_PCI_IDS = (
    "# Minimal pci.ids for demo mode\n"
    "10de  NVIDIA Corporation\n"
    "\t25a2  GA107M [GeForce RTX 3050 Mobile]\n"
    "\t2520  GA106M [GeForce RTX 3060 Mobile / Max-Q]\n"
    "1002  Advanced Micro Devices, Inc. [AMD/ATI]\n"
    "\t1638  Cezanne [Radeon Vega Series / Radeon Vega Mobile Series]\n"
    "8086  Intel Corporation\n"
    "\ta7a0  Raptor Lake-P [Iris Xe Graphics]\n"
)


def _dmi(vendor, name, version, family, bios, date, ec="1.0", board="LNVNB161216"):
    base = "/sys/class/dmi/id/"
    return {base + "sys_vendor": vendor, base + "product_name": name, base + "product_version": version,
            base + "product_family": family, base + "bios_version": bios, base + "bios_date": date,
            base + "ec_firmware_release": ec, base + "board_name": board}


def _battery(name="BAT0", status="Not charging", capacity=60, now=24.7, full=41.2, design=45.0,
             power=0.0, voltage=15.96, cycles=142, maker="Celxpert", model="L20C3PF0", tech="Li-poly", extra=None):
    base = f"/sys/class/power_supply/{name}/"
    files = {
        base + "type": "Battery", base + "present": "1", base + "status": status,
        base + "capacity": str(capacity), base + "energy_now": str(int(now * 1e6)),
        base + "energy_full": str(int(full * 1e6)), base + "energy_full_design": str(int(design * 1e6)),
        base + "power_now": str(int(power * 1e6)), base + "voltage_now": str(int(voltage * 1e6)),
        base + "voltage_min_design": str(int(15.36 * 1e6)), base + "cycle_count": str(cycles),
        base + "manufacturer": maker, base + "model_name": model, base + "technology": tech,
    }
    for key, value in (extra or {}).items():
        files[base + key] = value
    return files


def _adapter(name="ADP0", online=True):
    return {f"/sys/class/power_supply/{name}/type": "Mains",
            f"/sys/class/power_supply/{name}/online": "1" if online else "0"}


def _gpu(address, vendor, device, driver, boot_vga, status, state):
    base = f"/sys/bus/pci/devices/{address}/"
    return {
        "files": {base + "class": "0x030000", base + "vendor": vendor, base + "device": device,
                  base + "boot_vga": str(boot_vga), base + "power/runtime_status": status,
                  base + "power_state": state, f"/sys/bus/pci/drivers/{driver}/.keep": ""},
        "links": {base + "driver": f"/sys/bus/pci/drivers/{driver}"},
    }


def _system(os_name, kernel, cpu, vendor, threads, mem_kib, modules):
    files = {
        "/etc/os-release": f'NAME="{os_name.split()[0]}"\nPRETTY_NAME="{os_name}"\n',
        "/proc/sys/kernel/osrelease": kernel,
        "/proc/cpuinfo": "".join(_CPU_BLOCK.format(n=i, vendor=vendor, cpu=cpu) for i in range(threads)),
        "/proc/meminfo": f"MemTotal:       {mem_kib} kB\nMemFree:        4000000 kB\n",
        "/proc/bus/input/devices": "I: Bus=0018\nN: Name=\"ELAN0001:00 04F3:3140 Touchpad\"\n\n"
                                   "I: Bus=0011\nN: Name=\"AT Translated Set 2 keyboard\"\n",
        "/usr/share/hwdata/pci.ids": _PCI_IDS,
    }
    for module in modules:
        files[f"/sys/module/{module}/.keep"] = ""
    return files


def _merge(*parts) -> dict:
    files, links = {}, {}
    for part in parts:
        if "files" in part:
            files.update(part["files"])
            links.update(part.get("links", {}))
        else:
            files.update(part)
    return {"files": files, "links": links}


VPC = "/sys/bus/platform/devices/VPC2004:00/"
LEDS = "/sys/class/leds/"


def _profiles() -> dict:
    return {
        "ideapad-gaming-3": {
            "description": "IdeaPad Gaming 3 15ACH6, Ryzen 5 5600H + RTX 3050, Linux 7.0 (charge_types with Rapid Charge)",
            **_merge(
                _dmi("LENOVO", "82K2", "IdeaPad Gaming 3 15ACH6", "IdeaPad Gaming 3 15ACH6", "H3CN36WW", "08/24/2023", "1.36"),
                _battery(extra={"charge_types": "Fast Standard [Long_Life]"}),
                _adapter(),
                {VPC + "conservation_mode": "1", VPC + "fn_lock": "0", VPC + "usb_charging": "0",
                 "/sys/firmware/acpi/platform_profile": "balanced",
                 "/sys/firmware/acpi/platform_profile_choices": "low-power balanced performance",
                 LEDS + "platform::kbd_backlight/brightness": "1",
                 LEDS + "platform::kbd_backlight/max_brightness": "2"},
                _gpu("0000:01:00.0", "0x10de", "0x25a2", "nvidia", 0, "suspended", "D3cold"),
                _gpu("0000:05:00.0", "0x1002", "0x1638", "amdgpu", 1, "active", "D0"),
                _system("AnduinOS 2.0.6", "7.0.0-14-generic", "AMD Ryzen 5 5600H with Radeon Graphics",
                        "AuthenticAMD", 12, 15731840, ["ideapad_laptop", "nvidia", "amdgpu"]),
            ),
            "kv": {"power.profile": "balanced", "power.profile:choices": "power-saver balanced performance",
                   "gpu.mode": "on-demand", "gpu.mode:choices": "on-demand nvidia intel",
                   "audio.mic_mute": "off", "input.touchpad": "enabled",
                   "input.touchpad:choices": "enabled disabled disabled-on-external-mouse"},
        },
        "ideapad-legacy": {
            "description": "IdeaPad 5 14ALC05 on an older kernel (conservation_mode only, fan_mode, camera_power)",
            **_merge(
                _dmi("LENOVO", "82LM", "IdeaPad 5 14ALC05", "IdeaPad 5 14ALC05", "GLCN44WW", "02/14/2022", "1.44"),
                _battery(status="Charging", capacity=48, now=27.3, full=55.1, design=57.0, power=24.6,
                         cycles=311, maker="SMP", model="L19M4PF4"),
                _adapter(),
                {VPC + "conservation_mode": "0", VPC + "fn_lock": "1", VPC + "usb_charging": "1",
                 VPC + "camera_power": "1", VPC + "fan_mode": "1",
                 "/sys/firmware/acpi/platform_profile": "low-power",
                 "/sys/firmware/acpi/platform_profile_choices": "low-power balanced performance",
                 LEDS + "platform::kbd_backlight/brightness": "0",
                 LEDS + "platform::kbd_backlight/max_brightness": "1"},
                _gpu("0000:04:00.0", "0x1002", "0x1638", "amdgpu", 1, "active", "D0"),
                _system("Ubuntu 22.04.5 LTS", "6.8.0-52-generic", "AMD Ryzen 7 5700U with Radeon Graphics",
                        "AuthenticAMD", 16, 15731840, ["ideapad_laptop", "amdgpu"]),
            ),
            "kv": {},
        },
        "legion-5": {
            "description": "Legion 5 15ACH6H with Gamezone WMI power modes (incl. custom)",
            **_merge(
                _dmi("LENOVO", "82JU", "Legion 5 15ACH6H", "Legion 5 15ACH6H", "HHCN31WW", "03/30/2023", "1.31"),
                _battery(status="Discharging", capacity=83, now=66.4, full=78.9, design=80.0, power=19.8,
                         cycles=96, maker="SMP", model="L20M4PC1"),
                _adapter(online=False),
                {VPC + "conservation_mode": "0", VPC + "fn_lock": "0", VPC + "usb_charging": "0",
                 "/sys/class/power_supply/BAT0/charge_types": "Fast [Standard] Long_Life",
                 "/sys/firmware/acpi/platform_profile": "performance",
                 "/sys/firmware/acpi/platform_profile_choices": "quiet balanced balanced-performance performance custom",
                 LEDS + "platform::kbd_backlight/brightness": "2",
                 LEDS + "platform::kbd_backlight/max_brightness": "2"},
                _gpu("0000:01:00.0", "0x10de", "0x2520", "nvidia", 0, "active", "D0"),
                _gpu("0000:06:00.0", "0x1002", "0x1638", "amdgpu", 1, "active", "D0"),
                _system("Fedora Linux 43 (Workstation Edition)", "6.19.4-200.fc43.x86_64",
                        "AMD Ryzen 7 5800H with Radeon Graphics", "AuthenticAMD", 16, 32535040,
                        ["ideapad_laptop", "lenovo_wmi_gamezone", "nvidia", "amdgpu"]),
            ),
            "kv": {"gpu.mode": "hybrid", "gpu.mode:choices": "hybrid nvidia integrated"},
        },
        "thinkpad-t14": {
            "description": "ThinkPad T14 Gen 4 (start/stop thresholds, charge behaviour)",
            **_merge(
                _dmi("LENOVO", "21HD", "ThinkPad T14 Gen 4", "ThinkPad T14 Gen 4", "R2EET41W (1.22 )", "05/12/2025",
                     "1.15", "21HDCTO1WW"),
                _battery(status="Not charging", capacity=80, now=41.9, full=52.4, design=52.5, cycles=58,
                         maker="SMP", model="5B10W51867", tech="Li-poly",
                         extra={"charge_control_start_threshold": "75", "charge_control_end_threshold": "80",
                                "charge_behaviour": "[auto] inhibit-charge force-discharge"}),
                _adapter("AC"),
                {"/sys/firmware/acpi/platform_profile": "balanced",
                 "/sys/firmware/acpi/platform_profile_choices": "low-power balanced performance",
                 LEDS + "tpacpi::kbd_backlight/brightness": "0",
                 LEDS + "tpacpi::kbd_backlight/max_brightness": "2"},
                _gpu("0000:00:02.0", "0x8086", "0xa7a0", "i915", 1, "active", "D0"),
                _system("Debian GNU/Linux 13 (trixie)", "6.12.48+deb13-amd64", "13th Gen Intel(R) Core(TM) i5-1345U",
                        "GenuineIntel", 12, 16154624, ["thinkpad_acpi", "i915"]),
            ),
            "kv": {},
        },
        "generic": {
            "description": "Non-Lenovo laptop with only a stop threshold (e.g. ASUS)",
            **_merge(
                _dmi("ASUSTeK COMPUTER INC.", "Zenbook UX3402VA", "1.0", "Zenbook", "UX3402VA.310", "01/10/2024"),
                _battery(status="Discharging", capacity=71, now=52.0, full=73.1, design=75.0, power=7.4,
                         cycles=0, maker="ASUSTeK", model="ASUS Battery",
                         extra={"charge_control_end_threshold": "80"}),
                _adapter("AC0", online=False),
                _gpu("0000:00:02.0", "0x8086", "0xa7a0", "i915", 1, "active", "D0"),
                _system("Arch Linux", "6.17.9-arch1-1", "13th Gen Intel(R) Core(TM) i5-1340P", "GenuineIntel",
                        16, 16154624, ["i915"]),
            ),
            "kv": {"power.profile": "balanced", "power.profile:choices": "power-saver balanced performance"},
        },
    }


PROFILES = _profiles()
DEFAULT_PROFILE = "ideapad-gaming-3"


def build(profile: str, destination: str) -> str:
    """Write the fake tree for `profile` into `destination` (replacing it)."""
    if profile not in PROFILES:
        raise KeyError(profile)
    data = PROFILES[profile]
    if os.path.isdir(destination):
        shutil.rmtree(destination)
    os.makedirs(destination)
    for virtual, content in data["files"].items():
        real = os.path.join(destination, virtual.lstrip("/"))
        os.makedirs(os.path.dirname(real), exist_ok=True)
        if os.path.basename(real) == ".keep":
            continue
        with open(real, "w", encoding="utf-8") as handle:
            handle.write(content if content.endswith("\n") or not content else content + "\n")
    for virtual, target in data["links"].items():
        real = os.path.join(destination, virtual.lstrip("/"))
        os.makedirs(os.path.dirname(real), exist_ok=True)
        os.symlink(os.path.join(destination, target.lstrip("/")), real)
    if data.get("kv"):
        os.makedirs(os.path.join(destination, "demo"), exist_ok=True)
        with open(os.path.join(destination, "demo", "state.json"), "w", encoding="utf-8") as handle:
            json.dump(data["kv"], handle, indent=2)
    return destination


def cache_dir(profile: str) -> str:
    base = os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache")
    return os.path.join(base, "lenovo-control", "demo", profile)


def activate(profile: str, reset: bool = False) -> str:
    """Build (if needed) the persistent demo tree for `profile` and switch sysfs to it."""
    directory = cache_dir(profile)
    if reset or not os.path.isdir(directory):
        build(profile, directory)
    sysfs.set_root(directory)
    return directory
