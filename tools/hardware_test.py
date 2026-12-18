#!/usr/bin/env python3
"""Laptux hardware test: what a hardware report needs, from a real laptop (docs/testing/manual-checklist.md).

Run it on the laptop from a terminal in the graphical session, as your user, with Laptux installed:

    python3 hardware_test.py                 collect, try the settings through the CLI, then open Laptux and ask
                                             what you see
    python3 hardware_test.py --collect-only  only collect: no changes, no questions
    python3 hardware_test.py --after-reboot  after a reboot: did Laptux restore the saved settings?
    python3 hardware_test.py --suspend       suspend now, and check the saved settings after you wake it
    python3 hardware_test.py --lang id       in Indonesian (default: from $LANG)
    python3 hardware_test.py --out DIR       where the results go (default: next to this file, else ~)

Everything goes into one folder plus a .tar.gz of it, ready for a hardware report or for the maintainer.
Serial numbers, UUIDs and MAC addresses are never read, and anything shaped like a UUID or a MAC address
is removed from what is written. The CLI checks change settings only through Laptux (polkit may ask for
your password) and put every setting back as it was, also when you stop with Ctrl+C. Fan mode Silent is
switched back to Auto right after you answer. Standard library only, so it runs from a USB stick.

Tests run it on a recorded laptop: LAPTUX_SYSFS_ROOT points at the tree, which Laptux then reads too,
and LAPTUX_CLI names the laptux command. Nothing outside the tree is read and no system command runs.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import glob
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import time
from collections.abc import Callable
from dataclasses import dataclass

MAC = re.compile(r"\b[0-9a-fA-F]{2}(?:[:-][0-9a-fA-F]{2}){5}\b")
UUID = re.compile(r"\b[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}\b")
#: Never read: serial numbers, UUIDs, addresses, and uevent and modalias, which repeat them.
SECRET = re.compile(r"serial|uuid|address|uevent|modalias", re.IGNORECASE)
DMI = ("sys_vendor", "product_name", "product_version", "product_family", "product_sku", "board_vendor",
       "board_name", "board_version", "bios_vendor", "bios_version", "bios_date", "bios_release",
       "ec_firmware_release")
MODULES = re.compile(r"ideapad|lenovo|thinkpad|msi|asus|hp_wmi|dell|alienware|acer|platform_profile|wmi|nvidia|"
                     r"amdgpu|i915|^xe$")
KERNEL_LOG = re.compile(r"msi|ideapad|lenovo|platform.profile|wmi|battery|power.supply|hwmon|thermal|dkms|"
                        r"secure ?boot|lockdown|"
                        # The headline of a kernel warning: without it only its module list is kept.
                        r"cut here|WARNING:|BUG:|Oops|RIP:|Call Trace|end trace", re.IGNORECASE)
SERVICES = ("power-profiles-daemon", "tuned", "tuned-ppd", "tlp", "auto-cpufreq", "thermald", "laptux-restore")
SECURE_BOOT = "/sys/firmware/efi/efivars/SecureBoot-8be4df61-93ca-11d2-aa0d-00e098032b8c"
MSI_EC = "/sys/devices/platform/msi-ec"
HELPER = "/usr/libexec/laptux/laptux-helper"
STATE = "/var/lib/laptux/state.json"
#: Known settings that these laptops do not have: `laptux set` must exit with 4.
UNSUPPORTED = ("fan.mid_curve", "fan.cpu_curve", "power.on_lid_open", "privacy.block_recording")
START, END = "battery.charge_start_threshold", "battery.charge_end_threshold"
#: Charge limits tried on every laptop that has one; with a start threshold, it is set 10 below.
CHARGE_LIMITS = (60, 80, 100)

PASS, FAIL, SKIP, INFO = "pass", "fail", "skip", "info"
MARK = {PASS: "✔", FAIL: "✘", SKIP: "–", INFO: "ℹ"}


#: Terminal escape sequences (an arrow key typed where the line can't be edited) and control characters.
CONTROL = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|.)?|[\x00-\x08\x0b-\x1f\x7f]")


def scrub(text: str) -> str:
    return UUID.sub("<uuid removed>", MAC.sub("<mac removed>", text))


def plain(text: str) -> str:
    """A typed answer without escape sequences, so `^[[D` never ends up in the report."""
    return CONTROL.sub("", text)


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40] or "laptop"


@dataclass
class Result:
    code: int
    out: str
    err: str = ""

    @property
    def text(self) -> str:
        return (self.out + ("\n" + self.err if self.err else "")).strip()


class Test:
    def __init__(self, args) -> None:
        self.root = os.environ.get("LAPTUX_SYSFS_ROOT", "")
        self.cli = shlex.split(os.environ.get("LAPTUX_CLI", "laptux"))
        lang = args.lang or ("id" if os.environ.get("LANG", "").startswith("id") else "en")
        self.lang = lang if lang in ("en", "id") else "en"
        self.assume_yes = args.assume_yes
        self.no_input = False
        self.results: list[tuple[str, str, str, str]] = []
        self.originals: dict[tuple[str, bool], str] = {}
        self.features: dict[str, dict] = {}
        #: Settings whose change goes through the helper: each `laptux set` opens a password window.
        self.privileged: set[str] = set()
        self.vendor = self._vendor()
        self.live = self._live()
        name = self.read("/sys/class/dmi/id/product_version" if self.vendor == "lenovo"
                         else "/sys/class/dmi/id/product_name") or ""
        stamp = _dt.datetime.now().strftime("%Y%m%d-%H%M")
        mode = "-after-reboot" if args.after_reboot else "-suspend" if args.suspend else ""
        base = args.out or self._default_out()
        self.folder = os.path.join(base, f"laptux-test-{slug(name)}-{stamp}{mode}")
        os.makedirs(self.folder, exist_ok=True)

    # -- small helpers -------------------------------------------------------------------------
    def t(self, en: str, idn: str) -> str:
        return idn if self.lang == "id" else en

    def path(self, virtual: str) -> str:
        return self.root + virtual if self.root else virtual

    def read(self, virtual: str) -> str | None:
        if SECRET.search(os.path.basename(virtual)):
            return None
        try:
            with open(self.path(virtual), encoding="utf-8", errors="replace") as handle:
                return handle.read().strip()
        except OSError:
            return None

    def exists(self, virtual: str) -> bool:
        return os.path.exists(self.path(virtual))

    def glob(self, pattern: str) -> list[str]:
        found = sorted(glob.glob(self.path(pattern)))
        return [p[len(self.root):] for p in found] if self.root else found

    def files_in(self, directory: str) -> list[str]:
        """The readable attribute files directly in `directory`, secrets left out."""
        try:
            names = sorted(os.listdir(self.path(directory)))
        except OSError:
            return []
        return [f"{directory}/{n}" for n in names
                if not SECRET.search(n) and os.path.isfile(self.path(f"{directory}/{n}"))]

    def dump(self, directory: str) -> str:
        lines = []
        for path in self.files_in(directory):
            value = self.read(path)
            if value is not None:
                lines.append(f"{path} = {value}" if "\n" not in value else f"{path} =\n{value}")
        return "\n".join(lines)

    def run(self, argv: list[str], timeout: int = 60) -> Result:
        try:
            proc = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
        except FileNotFoundError:
            return Result(127, "", f"{argv[0]}: not found")
        except subprocess.TimeoutExpired:
            return Result(124, "", f"{argv[0]}: timed out")
        return Result(proc.returncode, proc.stdout, proc.stderr)

    def system(self, argv: list[str], timeout: int = 60) -> Result:
        """A command that looks at the real system: not run on a recorded laptop."""
        if self.root:
            return Result(0, "(not run on a recorded laptop)")
        return self.run(argv, timeout)

    def laptux(self, *args: str, experimental: bool = False) -> Result:
        # Long timeout: polkit may be waiting for the password.
        return self.run([*self.cli, *(["--experimental"] if experimental else []), *args], timeout=300)

    def write(self, name: str, text: str) -> None:
        with open(os.path.join(self.folder, name), "w", encoding="utf-8") as handle:
            handle.write(scrub(text).rstrip() + "\n")

    def say(self, en: str, idn: str) -> None:
        print(self.t(en, idn), flush=True)

    def heading(self, en: str, idn: str) -> None:
        text = self.t(en, idn)
        print(f"\n\033[1m== {text}\033[0m" if sys.stdout.isatty() else f"\n== {text}", flush=True)

    def record(self, section: str, title: str, status: str, note: str = "") -> None:
        self.results.append((section, title, status, scrub(note)))
        print(f"  {MARK[status]} {title}" + (f" — {note}" if note else ""), flush=True)

    def _vendor(self) -> str:
        name = (self.read("/sys/class/dmi/id/sys_vendor") or "").lower()
        if name.startswith("lenovo"):
            return "lenovo"
        if name.startswith("micro-star") or name == "msi":
            return "msi"
        return "other"

    def _live(self) -> bool:
        cmdline = self.read("/proc/cmdline") or ""
        return any(word in cmdline for word in ("boot=casper", "boot=live", "rd.live.image"))

    def _default_out(self) -> str:
        here = os.path.dirname(os.path.abspath(__file__))
        return here if os.access(here, os.W_OK) else os.path.expanduser("~")

    # -- questions ------------------------------------------------------------------------------
    def ask(self, section: str, en: str, idn: str) -> str:
        """Ask about something only a person can see. Returns PASS, FAIL or SKIP."""
        title = self.t(en, idn)
        if self.assume_yes:
            self.record(section, title, PASS, "(assumed)")
            return PASS
        if self.no_input:
            self.record(section, title, SKIP, self.t("no answer", "tidak dijawab"))
            return SKIP
        print(f"\n? {title}", flush=True)
        prompt = self.t("  [y] works  [n] does not  [s] skip  > ", "  [y] berhasil  [n] bermasalah  [s] lewati  > ")
        try:
            answer = ""
            while answer not in ("y", "n", "s"):
                answer = input(prompt).strip().lower()[:1]
            note = ""
            if answer == "n":
                note = plain(input(self.t("  What happened? ", "  Apa yang terjadi? "))).strip()
            elif answer == "s":
                note = plain(input(self.t("  Why (optional): ", "  Kenapa (boleh kosong): "))).strip()
        except EOFError:
            self.no_input = True
            self.record(section, title, SKIP, self.t("no answer", "tidak dijawab"))
            return SKIP
        status = {"y": PASS, "n": FAIL, "s": SKIP}[answer]
        self.results.append((section, title, status, scrub(note)))
        return status

    # -- settings through the CLI ----------------------------------------------------------------
    def load_features(self, experimental: bool = False) -> dict[str, dict]:
        result = self.laptux("list", "--json", experimental=experimental)
        try:
            features = {f["id"]: f for f in json.loads(result.out)}
        except (ValueError, TypeError, KeyError):
            return {}
        self.privileged.update(fid for fid, f in features.items() if f.get("privileged"))
        return features

    def set_value(self, feature_id: str, value: str, experimental: bool = False) -> Result:
        return self.change(feature_id, f"{feature_id} = {value}", ("set", feature_id, value), experimental)

    def change(self, feature_id: str, what: str, args: tuple[str, ...], experimental: bool = False) -> Result:
        """A command that changes `feature_id`, saying first when a password window opens: it can hide behind the
        terminal, and polkit asks again for every command (the app asks once)."""
        if feature_id in self.privileged:
            self.say(f"  Password window for {what} (it may be behind this terminal)",
                     f"  Jendela password untuk {what} (bisa tertutup terminal ini)")
        result = self.laptux(*args, experimental=experimental)
        if result.code == 124:
            self.say("  No password in 5 minutes: look for the window, or type Ctrl+C to stop and put everything back.",
                     "  Password tidak diisi dalam 5 menit: cari jendelanya, atau tekan Ctrl+C untuk berhenti dan "
                     "mengembalikan semua setelan.")
        return result

    def get(self, feature_id: str, experimental: bool = False) -> str:
        return self.laptux("get", feature_id, experimental=experimental).out.strip()

    def remember(self, feature_id: str, experimental: bool = False) -> None:
        key = (feature_id, experimental)
        if key not in self.originals:
            self.originals[key] = self.get(feature_id, experimental)

    def put_back(self) -> None:
        """Every setting the checks changed, as it was before. The two charge thresholds go back together, in an
        order the kernel accepts (`laptux threshold`)."""
        start = self.originals.pop((START, False), "")
        end = self.originals.pop((END, False), "") if start else ""
        for (feature_id, experimental), value in reversed(list(self.originals.items())):
            if value and self.get(feature_id, experimental) != value:
                result = self.set_value(feature_id, value, experimental=experimental)
                if result.code != 0:
                    self.could_not_put_back(feature_id, value, result)
        if start and end and (self.get(START), self.get(END)) != (start, end):
            result = self.change(END, f"{START} = {start}, {END} = {end}", ("threshold", f"{start}-{end}"))
            if result.code != 0:
                self.could_not_put_back("battery.charge_*_threshold", f"{start}-{end}", result)
        self.originals.clear()

    def could_not_put_back(self, feature_id: str, value: str, result: Result) -> None:
        self.say(f"Could not put {feature_id} back to {value}: {result.text}",
                 f"Tidak bisa mengembalikan {feature_id} ke {value}: {result.text}")

    def try_value(self, section: str, feature_id: str, value: str, experimental: bool = False,
                  sysfs: str | None = None, expect: str | None = None) -> bool:
        """Set a value through the CLI and read it back (and the sysfs file, when given)."""
        self.remember(feature_id, experimental)
        result = self.set_value(feature_id, value, experimental=experimental)
        files = {sysfs: expect if expect is not None else value} if sysfs else {}
        return self.verify(section, f"laptux set {feature_id} {value}", result, {feature_id: value}, files,
                           experimental)

    def try_thresholds(self, section: str, start: int, stop: int, files: dict[str, str | None]) -> None:
        """Both charge thresholds through `laptux threshold`. The kernel refuses a stop at or below the start, so
        one threshold set alone can fail where the pair, written in the right order, works."""
        self.remember(START)
        self.remember(END)
        pair = f"{start}-{stop}"
        result = self.change(END, f"{START} = {start}, {END} = {stop}", ("threshold", pair))
        expected = {START: str(start), END: str(stop)}
        self.verify(section, f"laptux threshold {pair}", result, expected,
                    {path: expected[fid] for fid, path in files.items() if path})

    def verify(self, section: str, title: str, result: Result, expected: dict[str, str], files: dict[str, str],
               experimental: bool = False) -> bool:
        """Record whether a change worked: the command exited 0, every setting reads back through Laptux, and every
        sysfs file holds what it should."""
        ok, note = result.code == 0, ""
        if not ok:
            note = f"exit {result.code}: {result.text.splitlines()[-1] if result.text else ''}"
        for feature_id, value in expected.items():
            got = self.get(feature_id, experimental)
            if ok and got != value:
                ok, note = False, self.t(f"reads back {got!r}", f"terbaca {got!r}")
        for path, value in files.items():
            actual = self.read(path) if ok else None
            if ok and actual != value:
                ok, note = False, f"{path} = {actual!r}"
        self.record(section, title, PASS if ok else FAIL, note)
        return ok

    def charge_limit_checks(self, section: str, after: Callable[[int], None] | None = None) -> None:
        """The charge limit, on any brand that has one: each stop value, read back through Laptux and sysfs.
        `after(stop)` runs after each stop value that worked (msi-ec moves the start threshold itself)."""
        battery = self.first("/sys/class/power_supply/BAT*")
        if END not in self.features or not battery:
            return
        files = {fid: next((f"{battery}/{name}" for name in names if self.exists(f"{battery}/{name}")), None)
                 for fid, names in ((START, ("charge_control_start_threshold", "charge_start_threshold")),
                                    (END, ("charge_control_end_threshold", "charge_stop_threshold")))}
        for stop in CHARGE_LIMITS:
            if START in self.features:
                self.try_thresholds(section, stop - 10, stop, files)
            elif self.try_value(section, END, str(stop), sysfs=files[END]) and after:
                after(stop)
        self.put_back()

    def toggle(self, section: str, feature_id: str, sysfs: str | None = None) -> None:
        for value, raw in (("on", "1"), ("off", "0")):
            self.try_value(section, feature_id, value, sysfs=sysfs, expect=raw if sysfs else None)

    def msi_driver(self) -> str:
        """"missing", "mainline" (msi-ec of the official kernel: charge limit only) or "dkms"."""
        if not self.exists("/sys/module/msi_ec") and not self.exists(MSI_EC):
            return "missing"
        return "dkms" if self.exists(f"{MSI_EC}/fw_version") else "mainline"

    def first(self, pattern: str) -> str | None:
        found = self.glob(pattern)
        return found[0] if found else None

    # -- 1. collect -----------------------------------------------------------------------------
    def collect(self) -> None:
        self.heading("Collecting (read-only)", "Mengumpulkan data (hanya membaca)")
        dmi = {name: self.read(f"/sys/class/dmi/id/{name}") for name in DMI}
        os_release = self.read("/etc/os-release") or ""
        version = self.laptux("--version")
        lines = [f"laptux: {version.text if version.code == 0 else 'not found'}",
                 f"kernel: {self.read('/proc/sys/kernel/osrelease')}",
                 f"kernel build: {self.read('/proc/sys/kernel/version')}",
                 f"live session: {'yes' if self.live else 'no'}",
                 f"secure boot: {self.secure_boot()}",
                 f"desktop: {os.environ.get('XDG_CURRENT_DESKTOP', '?')} ({os.environ.get('XDG_SESSION_TYPE', '?')})",
                 "", *(f"dmi {name}: {value}" for name, value in dmi.items() if value), "", os_release]
        self.write("system.txt", "\n".join(lines))
        modules = [name for name in sorted(os.listdir(self.path("/sys/module"))) if MODULES.search(name)] \
            if os.path.isdir(self.path("/sys/module")) else []
        self.write("modules.txt", "\n".join([
            "loaded (from /sys/module): " + " ".join(modules), "",
            "$ modinfo msi_ec", self.system(["modinfo", "msi_ec"]).text, "",
            "$ dkms status", self.system(["dkms", "status"]).text]))
        self.write("kernel-log.txt", self.kernel_log())
        power = [self.dump("/sys/firmware/acpi")]
        for directory in self.glob("/sys/class/platform-profile/*"):
            power.append(self.dump(directory))
        power += ["", "$ powerprofilesctl list", self.system(["powerprofilesctl", "list"]).text, ""]
        for unit in SERVICES:
            state = self.system(["systemctl", "is-active", unit]).out.strip()
            enabled = self.system(["systemctl", "is-enabled", unit]).out.strip()
            power.append(f"{unit}: {state or '?'} / {enabled or '?'}")
        self.write("power.txt", "\n".join(power))
        self.write("battery.txt", "\n\n".join(self.dump(d) for d in self.glob("/sys/class/power_supply/*")))
        self.write("hwmon.txt", self.hwmon())
        self.write("vendor.txt", self.vendor_files())
        lspci = self.system(["lspci", "-nn"]).text
        self.write("gpu.txt", "\n".join(line for line in lspci.splitlines()
                                        if re.search(r"VGA|3D|Display", line) or line.startswith("(")))
        if version.code != 0:
            self.record("Laptux", self.t("laptux is not installed", "laptux belum terpasang"), FAIL)
            return
        for name, args, experimental in (("laptux-status.txt", ("status",), False),
                                         ("laptux-status-experimental.txt", ("status",), True),
                                         ("laptux-list.json", ("list", "--json"), False),
                                         ("laptux-list-experimental.json", ("list", "--json"), True),
                                         ("laptux-doctor.txt", ("doctor",), False),
                                         ("laptux-report.txt", ("report",), False),
                                         ("laptux-report.json", ("report", "--json"), False)):
            self.write(name, self.laptux(*args, experimental=experimental).text)
        capture = self.laptux("report", "--capture", self.folder)
        archives = glob.glob(os.path.join(self.folder, "laptux-capture-*.tar.gz"))
        if capture.code == 0 and archives:
            leaks = self.leaks(archives[0])
            self.record("Laptux", "laptux report --capture", FAIL if leaks else PASS,
                        ", ".join(leaks) if leaks else os.path.basename(archives[0]))
        else:
            self.record("Laptux", "laptux report --capture", FAIL, capture.text)
        print(self.t(f"  Saved in {self.folder}", f"  Disimpan di {self.folder}"))

    def secure_boot(self) -> str:
        try:
            with open(self.path(SECURE_BOOT), "rb") as handle:
                data = handle.read()
            return "on" if len(data) >= 5 and data[4] == 1 else "off"
        except OSError:
            return self.system(["mokutil", "--sb-state"]).text.splitlines()[0] if not self.root else "unknown"

    def kernel_log(self) -> str:
        if self.root:
            return "(not read on a recorded laptop)"
        result = self.run(["dmesg"])
        if result.code != 0:
            self.say("Reading the kernel log needs sudo (your password, in this terminal):",
                     "Membaca log kernel butuh sudo (password kamu, di terminal ini):")
            result = self.run(["sudo", "dmesg"], timeout=120)
        if result.code != 0:
            return f"(could not read the kernel log: {result.text})"
        return "\n".join(line for line in result.out.splitlines() if KERNEL_LOG.search(line))

    def hwmon(self) -> str:
        blocks = []
        for directory in self.glob("/sys/class/hwmon/hwmon*"):
            names = [os.path.basename(p) for p in self.files_in(directory)]
            wanted = [n for n in names if re.search(r"_label$|_input$|^pwm\d|_target$|^fan\d+_(min|max)$", n)]
            lines = [f"{directory}: {self.read(directory + '/name')}", "  files: " + " ".join(names)]
            lines += [f"  {n} = {self.read(directory + '/' + n)}" for n in wanted]
            if any(n.endswith("_target") and n.startswith("fan") for n in names):
                lines.append("  NOTE: fanN_target present (fan curves through the fan curve service, PK-X09)")
            blocks.append("\n".join(lines))
        return "\n\n".join(blocks)

    def vendor_files(self) -> str:
        parts = []
        for directory in self.glob("/sys/bus/platform/devices/VPC2004:*"):
            parts.append(self.dump(directory))
        if self.exists(MSI_EC):
            parts.append(self.dump(MSI_EC))
            for sub in ("cpu", "gpu"):
                parts.append(self.dump(f"{MSI_EC}/{sub}"))
        for directory in self.glob("/sys/class/firmware-attributes/*"):
            names = sorted(os.listdir(self.path(directory + "/attributes"))) \
                if os.path.isdir(self.path(directory + "/attributes")) else []
            parts.append(f"{directory}: {len(names)} attributes: " + " ".join(names))
        return "\n\n".join(p for p in parts if p) or "(nothing vendor-specific found)"

    def leaks(self, archive: str) -> list[str]:
        found = []
        with tarfile.open(archive) as tar:
            for member in tar.getmembers():
                handle = tar.extractfile(member)
                text = handle.read().decode("utf-8", "replace") if handle else ""
                for word in ("product_serial", "board_serial", "chassis_serial", "product_uuid", "serial_number"):
                    if word in text:
                        found.append(f"{member.name}: {word}")
                if MAC.search(text) or UUID.search(text):
                    found.append(f"{member.name}: MAC or UUID")
        return found

    # -- 2. the CLI checks ---------------------------------------------------------------------
    def install_checks(self) -> None:
        if self.root:
            return
        self.heading("Installation", "Instalasi")
        mode = oct(os.stat(HELPER).st_mode & 0o777)[2:] if os.path.exists(HELPER) else None
        self.record("Install", f"{HELPER} mode 755", PASS if mode == "755" else FAIL, f"mode {mode}")
        enabled = self.system(["systemctl", "is-enabled", "laptux-restore.service"]).out.strip()
        self.record("Install", "laptux-restore.service enabled", PASS if enabled == "enabled" else FAIL, enabled)
        # Charge to full while off: the unit has to be running for its stop command to run at a power off.
        active = self.system(["systemctl", "is-active", "laptux-shutdown.service"]).out.strip()
        self.record("Install", "laptux-shutdown.service active", PASS if active == "active" else FAIL, active)

    def cli_checks(self) -> None:
        self.heading("Command line: Laptux changes settings, then puts them back",
                     "Command line: Laptux mengubah setelan, lalu mengembalikannya")
        self.say("Laptux may ask for your password (a polkit window). Type it there.",
                 "Laptux mungkin minta password (jendela polkit). Ketik di jendela itu.")
        section = "CLI"
        self.features = self.load_features()
        version = self.laptux("--version")
        self.record(section, "laptux --version", PASS if version.code == 0 else FAIL, version.text)
        helptext = self.laptux("--help")
        self.record(section, "laptux --help", PASS if helptext.code == 0 and "laptux" in helptext.out else FAIL)
        target = "power.profile" if "power.profile" in self.features else next(iter(self.features), None)
        if target:
            wrong = self.laptux("set", target, "not-a-value")
            self.record(section, self.t("a wrong value exits with 3", "nilai salah keluar dengan kode 3"),
                        PASS if wrong.code == 3 else FAIL, f"exit {wrong.code}")
        missing = next((fid for fid in UNSUPPORTED if fid not in self.features), None)
        if missing:
            unsupported = self.laptux("set", missing, "firmware")
            self.record(section, self.t(f"an unsupported setting ({missing}) exits with 4",
                                        f"setelan yang tidak didukung ({missing}) keluar dengan kode 4"),
                        PASS if unsupported.code == 4 else FAIL, f"exit {unsupported.code}")
        profile = self.features.get("power.profile")
        if profile:
            for value in profile.get("choices") or []:
                self.try_value("Power", "power.profile", value)
            self.put_back()
        backlight = self.features.get("keyboard.backlight")
        if backlight:
            for value in backlight.get("choices") or []:
                self.try_value("Keyboard", "keyboard.backlight", value)
            self.put_back()
        if self.vendor != "msi":  # msi_checks runs them, with the driver's own start threshold
            self.charge_limit_checks("Battery")
        if self.vendor == "lenovo":
            self.lenovo_checks()
        elif self.vendor == "msi":
            self.msi_checks()
        self.put_back()

    def msi_start_follows(self, stop: int) -> None:
        """msi-ec sets the start threshold to stop - 10 by itself."""
        battery = self.first("/sys/class/power_supply/BAT*")
        start = self.read(f"{battery}/charge_control_start_threshold")
        if start is not None:
            self.record("MSI", self.t(f"start threshold follows at {stop - 10}",
                                      f"start threshold ikut jadi {stop - 10}"),
                        PASS if start == str(stop - 10) else FAIL, f"{start}")

    def lenovo_checks(self) -> None:
        section = "Lenovo"
        vpc = self.first("/sys/bus/platform/devices/VPC2004:*")
        mode = self.features.get("battery.charge_mode")
        if mode:
            choices = mode.get("choices") or []
            self.try_value(section, "battery.charge_mode", "conservation")
            if "rapid" in choices:
                self.try_value(section, "battery.charge_mode", "rapid")  # turns Conservation mode off
                self.try_value(section, "battery.charge_mode", "conservation")
                result = self.laptux("rapid", "off")
                got = self.get("battery.charge_mode")
                self.record(section, self.t("laptux rapid off keeps Conservation mode",
                                            "laptux rapid off tidak mengubah Conservation mode"),
                            PASS if result.code == 0 and got == "conservation" else FAIL, f"now {got!r}")
            self.try_value(section, "battery.charge_mode", "standard")
            self.put_back()
        for feature_id, attribute in (("keyboard.fn_lock", "fn_lock"), ("usb.always_on", "usb_charging"),
                                      ("camera.power", "camera_power")):
            if feature_id in self.features:
                sysfs = f"{vpc}/{attribute}" if vpc and self.exists(f"{vpc}/{attribute}") else None
                self.toggle(section, feature_id, sysfs)
        fan = self.features.get("fan.mode")
        if fan:
            # Read back through Laptux only: some firmware reports Super silent as 133 in sysfs. Dust cleaning (2)
            # is left out: it runs a cleaning cycle.
            for value in [choice for choice in fan.get("choices") or [] if choice != "2"]:
                self.try_value(section, "fan.mode", value)
        self.put_back()
        doctor = self.laptux("doctor").text
        if "IdeaPad Gaming 3" in (self.read("/sys/class/dmi/id/product_version") or ""):
            self.record(section, self.t("Diagnostics: the note about the missing MUX switch",
                                        "Diagnostics: catatan tentang tidak adanya MUX switch"),
                        PASS if "MUX" in doctor else FAIL)
        targets = [p for p in self.glob("/sys/class/hwmon/hwmon*/fan*_target")]
        self.record(section, self.t("fan targets (lenovo-wmi-other) for fan curves",
                                    "target kipas (lenovo-wmi-other) untuk kurva kipas"), INFO,
                    ", ".join(targets) if targets else self.t("none on this laptop", "tidak ada di laptop ini"))

    def msi_checks(self) -> None:
        section = "MSI"
        doctor = self.laptux("doctor").text
        driver = self.msi_driver()
        if driver == "missing":
            self.record(section, self.t("msi-ec is not loaded", "msi-ec tidak termuat"), INFO,
                        self.t("see kernel-log.txt; install the DKMS driver and run this again",
                               "lihat kernel-log.txt; pasang driver DKMS lalu jalankan lagi"))
            self.record(section, self.t("Laptux says the driver is missing", "Laptux bilang drivernya tidak ada"),
                        PASS if "msi-ec" in doctor else FAIL)
            return
        if driver == "dkms":
            firmware = self.read(f"{MSI_EC}/fw_version") or ""
            self.record(section, self.t(f"EC firmware {firmware} in Diagnostics",
                                        f"Firmware EC {firmware} di Diagnostics"),
                        PASS if firmware and firmware in doctor else FAIL)
        self.charge_limit_checks(section, after=self.msi_start_follows)
        if driver == "mainline":
            self.record(section, self.t("msi-ec of the official kernel: charge limit only",
                                        "msi-ec bawaan kernel: hanya batas pengisian"), INFO,
                        self.t("install the DKMS driver and run this again for the other settings",
                               "pasang driver DKMS lalu jalankan lagi untuk setelan lainnya"))
            return
        boost = self.laptux("set", "fan.boost", "on")
        self.record(section, self.t("experimental settings need --experimental",
                                    "setelan eksperimental butuh --experimental"),
                    PASS if boost.code == 4 and "xperimental" in boost.text else FAIL, f"exit {boost.code}")
        experimental = self.load_features(experimental=True)
        shift = experimental.get("power.profile")
        if shift and shift.get("tier") == "experimental":
            for value in shift.get("choices") or []:
                self.try_value(section, "power.profile", value, experimental=True,
                               sysfs=f"{MSI_EC}/shift_mode")
        fan = experimental.get("fan.mode")
        if fan:
            for value in [v for v in fan.get("choices") or [] if v != "silent"]:
                self.try_value(section, "fan.mode", value, experimental=True, sysfs=f"{MSI_EC}/fan_mode")
            if "silent" in (fan.get("choices") or []):
                if self.try_value(section, "fan.mode", "silent", experimental=True, sysfs=f"{MSI_EC}/fan_mode"):
                    self.ask(section, "Fan mode Silent: do the fans stop within about 10 seconds? (Auto comes "
                             "back as soon as you answer.)",
                             "Mode kipas Silent: kipas berhenti dalam sekitar 10 detik? (Auto langsung "
                             "dikembalikan begitu kamu jawab.)")
                self.set_value("fan.mode", "auto", experimental=True)
        if "fan.boost" in experimental:
            if self.try_value(section, "fan.boost", "on", experimental=True):
                self.ask(section, "Cooler Boost on: do the fans spin up to full speed?",
                         "Cooler Boost nyala: kipas berputar sampai kecepatan penuh?")
            self.try_value(section, "fan.boost", "off", experimental=True)
        if "camera.power" in experimental:
            if self.try_value(section, "camera.power", "off", experimental=True):
                self.ask(section, "Camera off: does a camera app (GNOME Camera) find no camera?",
                         "Kamera mati: aplikasi kamera (GNOME Camera) tidak menemukan kamera?")
            self.try_value(section, "camera.power", "on", experimental=True)
        swap = experimental.get("keyboard.fn_win_swap")
        if swap:
            original = swap.get("value") or "left"
            other = "right" if original == "left" else "left"
            if self.try_value(section, "keyboard.fn_win_swap", other, experimental=True):
                self.ask(section, "Fn and Windows keys: are they swapped now?",
                         "Tombol Fn dan Windows: sekarang tertukar?")
        self.put_back()

    # -- 3. what a person has to look at ---------------------------------------------------------
    def open_app(self) -> None:
        """Open the Laptux window for the questions (a Laptux already in the tray shows its window instead).

        The first run on a real laptop skipped every question about the app: the person waited for it to open."""
        gui = None if self.root else shutil.which("laptux-gui")
        if gui:
            try:
                subprocess.Popen([gui], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL, start_new_session=True)
            except OSError:
                gui = None
        if gui:
            self.say("Laptux opens now (give it a few seconds). If no window shows, open Laptux from the app grid.",
                     "Laptux dibuka sekarang (tunggu beberapa detik). Kalau jendelanya tidak muncul, buka Laptux dari "
                     "daftar aplikasi.")
        else:
            self.say("Open Laptux from the app grid (or run laptux-gui in another terminal).",
                     "Buka Laptux dari daftar aplikasi (atau jalankan laptux-gui di terminal lain).")

    def questions(self) -> None:
        self.heading("Now in the app (answer y, n or s)", "Sekarang di aplikasi (jawab y, n, atau s)")
        self.open_app()
        q = self.ask
        q("App", "The window opens on 'My device' with the right model, BIOS version and OS, and no 'Demo mode'.",
          "Jendela terbuka di 'My device' dengan model, versi BIOS, dan OS yang benar, tanpa tulisan 'Demo mode'.")
        q("App", "Every page opens: My device, Battery, Performance, Devices, System, Settings.",
          "Semua halaman bisa dibuka: My device, Battery, Performance, Devices, System, Settings.")
        q("App", "Make the window narrow (about 360 px): the sidebar folds away and nothing is cut off.",
          "Kecilkan jendela (sekitar 360 px): sidebar terlipat dan tidak ada yang terpotong.")
        q("App", "Keyboard only: Tab, arrow keys, Enter and Escape reach every switch and button.",
          "Pakai keyboard saja: Tab, panah, Enter, dan Escape bisa menjangkau semua saklar dan tombol.")
        q("App", "Screen reader (Super+Alt+S): switches and rows are read with their names. Skip if you like.",
          "Pembaca layar (Super+Alt+S): saklar dan baris dibacakan namanya. Boleh dilewati.")
        q("Battery", "Battery page: charge, health, cycles and power match `upower -d`.",
          "Halaman Battery: persentase, kesehatan, siklus, dan daya cocok dengan `upower -d`.")
        q("Battery", "The status text matches what happens: charging, at the limit, on battery (unplug to try).",
          "Teks status sesuai kenyataan: mengisi, di batas, pakai baterai (coba cabut charger).")
        q("Battery", "Change a charge setting in the app: one password prompt; Cancel shows 'Authorization was "
          "cancelled.' and the old value comes back.",
          "Ubah setelan pengisian di aplikasi: muncul satu permintaan password; kalau Cancel muncul "
          "'Authorization was cancelled.' dan nilai lama kembali.")
        if self.vendor == "lenovo":
            q("Battery", "The Battery page and the dashboard say 'Conservation mode' (not 'Long life').",
              "Halaman Battery dan dashboard bertuliskan 'Conservation mode' (bukan 'Long life').")
            q("Battery", "Conservation mode on with the charger in: the battery stops charging and the status says "
              "it is resting. This can take a while: answer s and check later if needed.",
              "Conservation mode nyala dengan charger tercolok: baterai berhenti mengisi dan status bilang sedang "
              "istirahat. Bisa lama: jawab s dan cek nanti kalau perlu.")
        elif self.vendor == "msi" and self.msi_driver() != "missing":
            q("Battery", "Battery page: only 'Stop charging at', with the MSI note. At 60 with the battery above 60 and "
              "the charger in, it does not charge.",
              "Halaman Battery: hanya ada 'Stop charging at', dengan catatan MSI. Di 60 dengan baterai di atas 60 "
              "dan charger tercolok, baterai tidak mengisi.")
        q("Power", "Change the power mode with the keyboard (Fn+Q on Lenovo) or GNOME's quick settings: Laptux shows "
          "it within a few seconds.",
          "Ganti mode daya pakai keyboard (Fn+Q di Lenovo) atau quick settings GNOME: Laptux menampilkannya dalam "
          "beberapa detik.")
        q("Power", "Performance page: temperatures and fan speeds change every 2 seconds.",
          "Halaman Performance: suhu dan kecepatan kipas berubah tiap 2 detik.")
        q("Power", "Close the window (it stays in the tray) and watch `top` for a few seconds: Laptux uses no CPU.",
          "Tutup jendela (tetap di tray), lihat `top` beberapa detik: Laptux tidak memakai CPU.")
        q("Power", "Performance page: the NVIDIA GPU shows 'Sleeping' in grey when idle, and 'Active' while a game or "
          "`nvidia-smi -l 1` runs (Ctrl+C stops it): yellow on battery, green with the charger in.",
          "Halaman Performance: GPU NVIDIA bertuliskan 'Sleeping' abu-abu saat diam, dan 'Active' saat game atau "
          "`nvidia-smi -l 1` jalan (Ctrl+C untuk berhenti): kuning pakai baterai, hijau dengan charger.")
        if "keyboard.backlight" in self.features:
            q("Devices", "Keyboard backlight hotkey: the app follows the new level.",
              "Hotkey lampu keyboard: aplikasi ikut menunjukkan level baru.")
        q("Devices", "The microphone mute switch mutes and unmutes the microphone.",
          "Saklar mute mikrofon mematikan dan menyalakan mikrofon.")
        q("Devices", "Touchpad Off (keep a mouse at hand, or use only the keyboard): 'Keep this change?' appears, and "
          "without an answer the touchpad comes back on after 15 seconds.",
          "Touchpad Off (siapkan mouse, atau pakai keyboard saja): muncul 'Keep this change?', dan tanpa jawaban "
          "touchpad nyala lagi setelah 15 detik.")
        if self.vendor == "lenovo":
            q("Devices", "Press Fn+Esc: within 3 seconds Laptux's Fn Lock switch follows (answer any open password "
              "window first: the switch waits for it); switching it in the app changes the top row.",
              "Tekan Fn+Esc: dalam 3 detik saklar Fn Lock di Laptux ikut berubah (jawab dulu jendela password yang "
              "masih terbuka: saklar menunggunya); mengubahnya di aplikasi mengubah baris atas.")
            if "usb.always_on" in self.features:
                q("Devices", "Always-on USB on: a phone charges while the laptop sleeps. Skip if you have no time.",
                  "Always-on USB nyala: HP tetap mengisi saat laptop tidur. Boleh dilewati.")
            if "fan.mode" in self.features:
                q("Devices", "Fan mode in the app: Super silent is quieter than Efficient thermal dissipation (listen "
                  "for a minute in each). Put it back afterwards.",
                  "Fan mode di aplikasi: Super silent lebih senyap daripada Efficient thermal dissipation "
                  "(dengarkan semenit di tiap mode). Kembalikan sesudahnya.")
        if self.vendor == "msi" and self.msi_driver() == "dkms":
            q("Devices", "With Experimental features off, the dashboard says 'More MSI settings are available' and the "
              "Devices page shows none of them.",
              "Dengan Experimental features mati, dashboard bertuliskan 'More MSI settings are available' dan "
              "halaman Devices tidak menampilkannya.")
            q("Devices", "Settings → Advanced → Experimental features: the warning appears; Cancel keeps it off; Turn On "
              "rebuilds the window and each experimental setting has the 'Experimental' badge.",
              "Settings → Advanced → Experimental features: peringatan muncul; Cancel tetap mati; Turn On membangun "
              "ulang jendela dan tiap setelan eksperimental punya label 'Experimental'.")
        elif self.vendor == "msi" and self.msi_driver() == "missing":
            q("Devices", "The dashboard shows 'The msi-ec driver is not loaded' with a 'Learn more' link.",
              "Dashboard menampilkan 'The msi-ec driver is not loaded' dengan tautan 'Learn more'.")
        q("System", "System → Backends lists which driver or service each setting uses (a read-only list: nothing "
          "to change there).",
          "System → Backends menampilkan driver atau layanan yang dipakai tiap setelan (hanya daftar: tidak ada "
          "yang bisa diubah di sana).")
        q("System", "System → Diagnostics: no warning you did not expect; 'Copy report' copies text.",
          "System → Diagnostics: tidak ada peringatan yang aneh; 'Copy report' menyalin teks.")
        q("System", "Firmware updates: 'Check now' answers.", "Firmware updates: 'Check now' memberi jawaban.")
        q("Tray", "Close the window: the tray icon stays; its menu shows the battery line, power modes and charging "
          "shortcuts, and they work.",
          "Tutup jendela: ikon tray tetap ada; menunya menampilkan baris baterai, mode daya, dan pintasan pengisian, "
          "dan semuanya berfungsi.")
        if not self.live:
            q("Tray", "'Start at login' on, log out and in: Laptux starts hidden in the tray.",
              "'Start at login' nyala, logout lalu login: Laptux mulai tersembunyi di tray.")
        q("Look", "Settings → Language → Bahasa Indonesia: every page is in Indonesian. Then Arabic: the layout is "
          "mirrored. Switch back after.",
          "Settings → Language → Bahasa Indonesia: semua halaman berbahasa Indonesia. Lalu Arab: tata letak "
          "terbalik kanan-kiri. Kembalikan sesudahnya.")
        q("Look", "A few themes and light/dark mode look right on every page.",
          "Beberapa tema dan mode terang/gelap tampil benar di semua halaman.")

    # -- after a reboot or a suspend ---------------------------------------------------------------
    def saved(self) -> dict:
        try:
            with open(self.path(STATE), encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    def compare_saved(self, section: str) -> None:
        data = self.saved()
        settings = data.get("settings") or {}
        if not settings:
            self.record(section, self.t("no saved settings", "tidak ada setelan tersimpan"), INFO, STATE)
            return
        if not data.get("restore", True):
            self.record(section, self.t("restoring is turned off", "pemulihan dimatikan"), INFO)
        for feature_id, value in settings.items():
            got = self.get(feature_id)
            self.record(section, f"{feature_id} = {value}", PASS if got == value else FAIL,
                        "" if got == value else self.t(f"now {got!r}", f"sekarang {got!r}"))

    def after_reboot(self) -> None:
        self.heading("After a reboot: saved settings", "Setelah reboot: setelan tersimpan")
        if self.live:
            self.record("Restore", self.t("a live session forgets everything at reboot",
                                          "sesi live melupakan semuanya saat reboot"), SKIP)
            return
        self.compare_saved("Restore")
        # The settings can also come back because the firmware keeps them: check that the unit really ran.
        if not self.root:
            started = self.system(["systemctl", "show", "laptux-restore.service", "-p",
                                   "ExecMainStartTimestampMonotonic", "--value"]).out.strip()
            self.record("Restore", self.t("laptux-restore.service ran at this boot",
                                          "laptux-restore.service jalan saat boot ini"),
                        PASS if started not in ("", "0") else FAIL,
                        "" if started not in ("", "0") else self.t(
                            "not started: look for an ordering cycle in journalctl -b",
                            "tidak jalan: cari ordering cycle di journalctl -b"))
        journal = self.system(["journalctl", "-b", "-u", "laptux-restore", "--no-pager"])
        self.write("restore-journal.txt", journal.text)

    def suspend(self) -> None:
        self.heading("Suspend and resume", "Suspend lalu bangun lagi")
        if self.root:
            self.record("Resume", "suspend", SKIP, "recorded laptop")
            return
        self.say("The laptop goes to sleep in 5 seconds. Wake it with the power button or the lid.",
                 "Laptop akan tidur dalam 5 detik. Bangunkan dengan tombol power atau buka lid.")
        time.sleep(5)
        before = time.clock_gettime(time.CLOCK_BOOTTIME) - time.monotonic()
        self.system(["systemctl", "suspend"])
        deadline = time.monotonic() + 600
        while time.monotonic() < deadline:
            if time.clock_gettime(time.CLOCK_BOOTTIME) - time.monotonic() - before > 3:
                break
            time.sleep(0.5)
        self.say("Awake. Waiting 15 seconds for Laptux to restore…", "Sudah bangun. Menunggu 15 detik…")
        time.sleep(15)
        self.compare_saved("Resume")

    # -- results -----------------------------------------------------------------------------------
    def finish(self) -> str:
        sections: dict[str, list[tuple[str, str, str]]] = {}
        for section, title, status, note in self.results:
            sections.setdefault(section, []).append((title, status, note))
        lines = ["# Laptux hardware test", ""]
        for section, items in sections.items():
            lines += [f"## {section}", ""]
            for title, status, note in items:
                box = "[x]" if status == PASS else "[ ]"
                extra = {FAIL: " FAIL", SKIP: " skipped", INFO: " info"}.get(status, "")
                lines.append(f"- {box}{extra} {title}" + (f" — {note}" if note else ""))
            lines.append("")
        self.write("checks.md", "\n".join(lines))
        counts = {status: sum(1 for r in self.results if r[2] == status) for status in (PASS, FAIL, SKIP, INFO)}
        dmi = {name: self.read(f"/sys/class/dmi/id/{name}") for name in DMI}
        summary = ["# Summary for docs/hardware", "", "| Field | Value |", "|---|---|"]
        summary += [f"| DMI `{name}` | `{value}` |" for name, value in dmi.items() if value]
        if self.exists(MSI_EC):
            summary.append(f"| msi-ec `fw_version` | `{self.read(MSI_EC + '/fw_version')}` |")
        summary += [f"| Kernel | `{self.read('/proc/sys/kernel/osrelease')}` |",
                    f"| Live session | {'yes' if self.live else 'no'} |", "",
                    f"Checks: {counts[PASS]} passed, {counts[FAIL]} failed, {counts[SKIP]} skipped.", ""]
        summary += [f"- FAIL {section}: {title}" + (f" — {note}" if note else "")
                    for section, title, status, note in self.results if status == FAIL]
        self.write("summary.md", "\n".join(summary))
        archive = self.folder + ".tar.gz"
        with tarfile.open(archive, "w:gz") as tar:
            tar.add(self.folder, arcname=os.path.basename(self.folder))
        self.heading("Done", "Selesai")
        self.say(f"{counts[PASS]} passed, {counts[FAIL]} failed, {counts[SKIP]} skipped.",
                 f"{counts[PASS]} berhasil, {counts[FAIL]} bermasalah, {counts[SKIP]} dilewati.")
        self.say(f"Bring this file back: {archive}", f"Bawa file ini: {archive}")
        return archive


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Laptux hardware test (docs/testing/manual-checklist.md)")
    parser.add_argument("--collect-only", action="store_true", help="only collect: no changes, no questions")
    parser.add_argument("--after-reboot", action="store_true", help="check the settings Laptux restored at boot")
    parser.add_argument("--suspend", action="store_true", help="suspend, then check the restored settings")
    parser.add_argument("--no-questions", action="store_true", help="collect and run the CLI checks, ask nothing")
    parser.add_argument("--lang", choices=("en", "id"), help="language of the messages")
    parser.add_argument("--out", metavar="DIR", help="where the results go")
    parser.add_argument("--assume-yes", action="store_true", help=argparse.SUPPRESS)  # tests
    args = parser.parse_args(argv)
    if sys.platform != "linux" and not os.environ.get("LAPTUX_SYSFS_ROOT"):
        print("Run this on the laptop, under Linux.", file=sys.stderr)
        return 2
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        print("Run this as your user, not with sudo: Laptux asks for the password when it needs it.",
              file=sys.stderr)
        return 2
    if sys.stdin.isatty():
        try:
            import readline  # noqa: F401  # arrow keys and editing in the typed answers
        except ImportError:  # a Python built without it still works; plain() cleans the answers
            pass
    test = Test(args)
    if not os.environ.get("LAPTUX_CLI") and shutil.which(test.cli[0]) is None and not args.collect_only:
        here = os.path.dirname(os.path.abspath(__file__))
        debs = sorted(glob.glob(os.path.join(here, "laptux_*_all.deb")))
        test.say("Laptux is not installed. Install it first, then run this again:",
                 "Laptux belum terpasang. Pasang dulu, lalu jalankan ini lagi:")
        print(f"  sudo apt install {shlex.quote(debs[-1]) if debs else './laptux_VERSION_all.deb'}")
        return 2
    try:
        if args.after_reboot:
            test.after_reboot()
        elif args.suspend:
            test.suspend()
        else:
            test.collect()
            if not args.collect_only:
                test.install_checks()
                test.cli_checks()
                if not args.no_questions:
                    test.questions()
    except KeyboardInterrupt:
        print()
        test.say("Stopped. Putting the settings back…", "Dihentikan. Mengembalikan setelan…")
    except Exception:  # noqa: BLE001 - keep what was found so far, and say what broke
        import traceback

        test.write("tool-error.txt", traceback.format_exc())
        test.record("Tool", test.t("the test tool itself failed", "alat tesnya sendiri error"), FAIL,
                    "tool-error.txt")
    finally:
        test.put_back()
    test.finish()
    return 0


if __name__ == "__main__":
    sys.exit(main())
