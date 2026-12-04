"""The read-only BIOS settings viewer (roadmap package PK-X01): /sys/class/firmware-attributes."""

import contextlib
import io
import json
import os
import unittest
from unittest import mock

from laptux import cli
from laptux.backends.generic import firmware_attributes as fa
from laptux.core import report, sysfs
from tests.helpers import FakeMachineTest

THINKLMI = "/sys/devices/virtual/firmware-attributes/thinklmi"
HP = "/sys/devices/virtual/firmware-attributes/hp-bioscfg"


class Secrets(unittest.TestCase):
    def test_names_that_look_like_secrets(self):
        for name in ("Serial Number", "SerialNo", "Asset Tracking Number", "Asset", "Ownership Tag", "UUID",
                     "Universally Unique Identifier (UUID)", "PasswordCountExceededError", "Setup Pwd",
                     "System Board CT Number", "ServiceTag"):
            with self.subTest(name):
                self.assertTrue(fa.is_secret(name))
        for name in ("WakeOnLAN", "SecureBoot", "Serial Port", "Boot Order", "USB Charging"):
            with self.subTest(name):
                self.assertFalse(fa.is_secret(name))

    def test_device_names(self):
        self.assertEqual(fa.device_driver("thinklmi"), ("Lenovo", "think-lmi"))
        self.assertEqual(fa.device_driver("lenovo-wmi-other-0"), ("Lenovo", "lenovo-wmi-other"))
        self.assertEqual(fa.device_driver("something-new"), ("", "something-new"))


class ThinkPad(FakeMachineTest):
    profile = "thinkpad-t14"

    def device(self):
        devices = fa.read_devices()
        self.assertEqual([d.name for d in devices], ["thinklmi"])
        return devices[0]

    def test_settings(self):
        device = self.device()
        self.assertEqual((device.vendor, device.driver, device.pending_reboot), ("Lenovo", "think-lmi", False))
        names = [s.name for s in device.settings]
        self.assertEqual(sorted(names), ["BootMode", "BootOrder", "IntelVirtualizationTechnology", "SecureBoot",
                                         "USBPortAccess", "WakeOnLAN"])  # PasswordCountExceededError is left out
        self.assertEqual([s.group for s in device.settings],  # sorted by group, then by name
                         ["security", "boot", "boot", "virtualization", "network", "devices"])
        wol = next(s for s in device.settings if s.name == "WakeOnLAN")
        self.assertEqual((wol.type, wol.current, wol.choices), ("enumeration", "ACOnly",
                                                                ("Disable", "ACOnly", "ACandBattery", "Enable")))
        self.assertEqual(next(s for s in device.settings if s.name == "BootOrder").type, "string")

    def test_values_only_root_may_read(self):
        real_read = sysfs.read

        def read(path, default=None):
            return None if path and path.endswith("WakeOnLAN/current_value") else real_read(path, default)

        with mock.patch.object(sysfs, "read", side_effect=read):
            device = self.device()
        wol = next(s for s in device.settings if s.name == "WakeOnLAN")
        self.assertFalse(wol.readable)
        self.assertEqual(wol.choices[0], "Disable")  # world-readable files still show
        self.assertEqual(device.unreadable, 1)

    def test_authentication_is_never_read(self):
        with mock.patch.object(sysfs, "read", wraps=sysfs.read) as read:
            self.device()
        paths = [str(call.args[0]) for call in read.call_args_list]
        self.assertTrue(paths)
        self.assertFalse([p for p in paths if "authentication" in p or "PasswordCount" in p])

    def test_a_second_device(self):
        """hp-bioscfg next to think-lmi: other types, secrets, scrubbed values, a pending restart."""
        attrs = f"{HP}/attributes"
        for name, files in {
            "Serial Number": {"type": "string", "current_value": "5CD1234XYZ"},
            "Asset Tracking Number": {"type": "string", "current_value": "IT-0042"},
            "UUID": {"type": "string", "current_value": "4c4c4544-0042-3510-8051-b4c04f4b3333"},
            "Boot Order": {"type": "ordered-list", "current_value": "NVMe,USB,Network",
                           "elements": "NVMe;USB;Network"},
            "Power-On Delay": {"type": "integer", "current_value": "10", "min_value": "0", "max_value": "60",
                               "scalar_increment": "5"},
            "Wake On LAN Address": {"type": "string", "current_value": "MAC AA:BB:CC:DD:EE:FF",
                                    "min_length": "0", "max_length": "32"},
            "Sure_Start": {},  # an audit log directory, not a setting
        }.items():
            os.makedirs(self.path(f"{attrs}/{name}"), exist_ok=True)
            for field, value in files.items():
                self.write(f"{attrs}/{name}/{field}", value)
        self.write(f"{attrs}/pending_reboot", "1")
        self.write(f"{HP}/authentication/Setup Password/is_enabled", "1")
        os.symlink(self.path(HP), self.path("/sys/class/firmware-attributes/hp-bioscfg"))

        hp = fa.read_devices()[0]
        self.assertEqual((hp.name, hp.vendor, hp.pending_reboot), ("hp-bioscfg", "HP", True))
        by_name = {s.name: s for s in hp.settings}
        self.assertEqual(sorted(by_name), ["Boot Order", "Power-On Delay", "Wake On LAN Address"])
        self.assertEqual(by_name["Boot Order"].choices, ("NVMe", "USB", "Network"))
        self.assertEqual((by_name["Power-On Delay"].minimum, by_name["Power-On Delay"].maximum,
                          by_name["Power-On Delay"].step), (0, 60, 5))
        self.assertEqual(by_name["Wake On LAN Address"].current, "MAC <mac removed>")
        self.assertEqual(by_name["Wake On LAN Address"].max_length, 32)
        self.assertEqual(len(fa.read_devices()), 2)


class Cli(FakeMachineTest):
    profile = "thinkpad-t14"

    def run_cli(self, *args) -> str:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(cli.main(["--no-color", "bios", *args]), 0)
        return out.getvalue()

    def test_text(self):
        text = self.run_cli()
        self.assertIn("BIOS settings (read-only)", text)
        self.assertIn("thinklmi  Lenovo, think-lmi · 6 settings", text)
        self.assertRegex(text, r"WakeOnLAN +ACOnly +Choice · Disable, ACOnly, ACandBattery, Enable")
        self.assertRegex(text, r"BootOrder +NVMe0:USBHDD:PXEBOOT +Text")
        self.assertNotIn("Password", text)
        self.assertNotIn("only root may read", text)

    def test_search(self):
        text = self.run_cli("secure")
        self.assertIn("SecureBoot", text)
        self.assertNotIn("WakeOnLAN", text)

    def test_json(self):
        data = json.loads(self.run_cli("--json"))
        (device,) = data["devices"]
        self.assertEqual((device["name"], device["vendor"], device["pending_reboot"]), ("thinklmi", "Lenovo", False))
        wol = next(s for s in device["settings"] if s["name"] == "WakeOnLAN")
        self.assertEqual((wol["type"], wol["current_value"], wol["readable"]), ("enumeration", "ACOnly", True))
        self.assertEqual(wol["choices"], ["Disable", "ACOnly", "ACandBattery", "Enable"])

    def test_values_only_root_may_read(self):
        real_read = sysfs.read

        def read(path, default=None):
            return None if path and path.endswith("current_value") else real_read(path, default)

        with mock.patch.object(sysfs, "read", side_effect=read):
            text = self.run_cli()
        self.assertRegex(text, r"WakeOnLAN +\? ")
        self.assertIn("only root may read: sudo laptux bios", text)

    def test_listed_in_the_help(self):
        from laptux.cli.main import help_text

        self.assertIn("bios [--json] [SEARCH]", help_text())


class Capture(FakeMachineTest):
    """laptux report --capture: the settings' files, never authentication/ or a secret."""

    profile = "thinkpad-t14"
    BASE = "/sys/class/firmware-attributes/thinklmi"

    def test_settings_are_captured(self):
        files, _dirs, _links = report.collect()
        self.assertEqual(files[f"{self.BASE}/attributes/WakeOnLAN/current_value"], "ACOnly")
        self.assertEqual(files[f"{self.BASE}/attributes/WakeOnLAN/possible_values"], "Disable;ACOnly;ACandBattery;Enable")
        self.assertEqual(files[f"{self.BASE}/attributes/pending_reboot"], "0")
        self.assertFalse([path for path in files if "PasswordCount" in path or "authentication" in path])

    def test_no_secret_is_captured(self):
        attrs = "/sys/devices/virtual/firmware-attributes/hp-bioscfg/attributes"
        secrets = {"Serial Number": "5CD1234XYZ", "Asset Tracking Number": "IT-0042", "Ownership Tag": "ACME"}
        for name, value in secrets.items():
            self.write(f"{attrs}/{name}/type", "string")
            self.write(f"{attrs}/{name}/current_value", value)
        self.write(f"{attrs}/Hidden/type", "string")
        self.write(f"{attrs}/Hidden/display_name", "System Board CT Number")  # a secret by its display name
        self.write(f"{attrs}/Hidden/current_value", "PCTAB12345")
        self.write(f"{attrs}/Boot Delay/type", "integer")
        self.write(f"{attrs}/Boot Delay/current_value", "5")
        self.write(f"{attrs}/Network Address/type", "string")
        self.write(f"{attrs}/Network Address/current_value", "AA:BB:CC:DD:EE:FF")
        self.write("/sys/devices/virtual/firmware-attributes/hp-bioscfg/authentication/Setup Password/is_enabled", "1")
        os.symlink(self.path("/sys/devices/virtual/firmware-attributes/hp-bioscfg"),
                   self.path("/sys/class/firmware-attributes/hp-bioscfg"))
        files, _dirs, _links = report.collect()
        text = "\n".join(f"{path} = {value}" for path, value in files.items())
        for value in (*secrets.values(), "PCTAB12345", "AA:BB:CC:DD:EE:FF", "Setup Password"):
            self.assertNotIn(value, text)
        self.assertEqual(files["/sys/class/firmware-attributes/hp-bioscfg/attributes/Boot Delay/current_value"], "5")
        self.assertEqual(files["/sys/class/firmware-attributes/hp-bioscfg/attributes/Network Address/current_value"],
                         "<mac removed>")


class Groups(unittest.TestCase):
    def test_keywords(self):
        cases = {
            "SecureBoot": "security", "TPM State": "security", "UEFI Boot Order": "boot", "LegacyOrom": "boot",
            "Virtualization Technology (VTx)": "virtualization", "VtForDirectIo": "virtualization",
            "WakeOnLan": "network", "Wake On LAN": "network", "EthernetLANAccess": "network",
            "KbdBacklightTimeoutAc": "devices", "Backlit keyboard timeout": "devices", "USBPortAccess": "devices",
            "Num Lock State at Power-On": "devices", "PrimaryBattChargeCfg": "power", "Fast Charge": "power",
            "AcPwrRcvry": "power", "BlockSleep": "power", "Fan Always on while on AC Power": "power",
            "Save Custom Defaults": "other", "OS Recovery Agent URL": "other", "Thermal Balanced Mode": "power",
        }
        for name, group in cases.items():
            with self.subTest(name):
                self.assertEqual(fa.group_of(name, name), group)


class Latitude7440(FakeMachineTest):
    """dell-wmi-sysman (PK-V06); values as root reads them."""

    profile = "latitude-7440"

    def test_groups_words_and_defaults(self):
        (device,) = fa.read_devices()
        by_name = {s.name: s for s in device.settings}
        self.assertEqual({s.group for s in device.settings},
                         {"security", "virtualization", "network", "devices", "power"})
        charge = by_name["PrimaryBattChargeCfg"]
        self.assertIn("Primarily AC use", fa.limits(charge))  # Dell's PrimAcUse, from the plugin's BIOS_SETTINGS
        self.assertEqual(by_name["WakeOnLan"].label("LanWithPxeBoot"), "LAN with PXE boot")
        self.assertIn("default 90", fa.details(by_name["CustomChargeStop"]))  # current 80
        self.assertNotIn("default", fa.details(by_name["SecureBoot"]))  # current is the default
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            cli.main(["--no-color", "bios"])
        text = out.getvalue()
        self.assertRegex(text, r"Battery and power\n +AC Power Recovery")
        self.assertIn("Primarily AC use", text)

    def test_default_when_only_root_may_read(self):
        real_read = sysfs.read

        def read(path, default=None):
            return None if path and path.endswith("current_value") else real_read(path, default)

        with mock.patch.object(sysfs, "read", side_effect=read):
            (device,) = fa.read_devices()
        charge = next(s for s in device.settings if s.name == "PrimaryBattChargeCfg")
        self.assertFalse(charge.readable)
        self.assertTrue(fa.details(charge).endswith("default Adaptive"))

    def test_settings(self):
        (device,) = fa.read_devices()
        self.assertEqual((device.name, device.vendor, device.driver), ("dell-wmi-sysman", "Dell", "dell-wmi-sysman"))
        by_name = {s.name: s for s in device.settings}
        self.assertNotIn("Asset", by_name)
        self.assertEqual(len(by_name), 13)
        charge = by_name["PrimaryBattChargeCfg"]
        self.assertEqual((charge.display_name, charge.current, charge.default),
                         ("Primary Battery Charge Configuration", "Custom", "Adaptive"))
        self.assertIn("PrimAcUse", charge.choices)
        start = by_name["CustomChargeStart"]
        self.assertEqual((start.minimum, start.maximum, start.step), (50, 95, 1))

    def test_no_secret_anywhere(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            cli.main(["--no-color", "bios"])
            cli.main(["bios", "--json"])
        files, _dirs, _links = report.collect()
        for text in (out.getvalue(), json.dumps(files)):
            self.assertNotIn("FAKE-", text)
            self.assertNotIn("authentication", text)


class EliteBook840(FakeMachineTest):
    """hp-bioscfg (PK-V06): HP's own types, ranges and secrets."""

    profile = "elitebook-840"

    def test_settings(self):
        (device,) = fa.read_devices()
        self.assertEqual((device.name, device.vendor), ("hp-bioscfg", "HP"))
        names = [s.name for s in device.settings]
        for left_out in ("Serial Number", "Asset Tracking Number", "Ownership Tag", "System Board CT Number",
                         "Secure Platform Management Key Endorsement Key", "Password Minimum Length", "Sure_Start"):
            self.assertNotIn(left_out, names)
        by_name = {s.name: s for s in device.settings}
        delay = by_name["Power-On Delay"]  # lower_bound and upper_bound, not min_value and max_value
        self.assertEqual((delay.minimum, delay.maximum, delay.step), (0, 60, 5))
        order = by_name["UEFI Boot Order"]
        self.assertEqual((order.type, order.choices), ("ordered-list", ("NVMe0", "USB:", "NETWORK IPV4:EMBEDDED:1")))
        self.assertEqual(by_name["Battery Health Manager"].current, "Maximize my battery health")

    def test_no_secret_anywhere(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            cli.main(["--no-color", "bios"])
            cli.main(["bios", "--json"])
        files, _dirs, _links = report.collect()
        for text in (out.getvalue(), json.dumps(files)):
            self.assertNotIn("FAKE-", text)
            self.assertNotIn("Endorsement", text)
            self.assertNotIn("audit_log", text)


class GalaxyBook(FakeMachineTest):
    profile = "galaxy-book4-ultra"

    def test_samsung_device(self):
        (device,) = fa.read_devices()
        self.assertEqual((device.name, device.vendor), ("samsung-galaxybook", "Samsung"))
        self.assertIn("Power On Lid Open", [s.display_name for s in device.settings])


class NoDevice(FakeMachineTest):
    profile = "generic-only"

    def test_nothing(self):
        self.assertEqual(fa.read_devices(), [])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(cli.main(["bios"]), 0)
        self.assertIn("exposes no BIOS settings", out.getvalue())


if __name__ == "__main__":
    unittest.main()
