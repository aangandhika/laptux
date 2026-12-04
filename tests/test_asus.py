"""ASUS plugin (PK-V05): asusd and supergfxd over D-Bus when they run, the generic backends otherwise."""

import shutil
import unittest

from laptux import helper
from laptux.backends.generic.battery import ChargeEndThreshold
from laptux.backends.generic.devices import KbdBacklightSysfs
from laptux.backends.generic.power import PlatformProfile
from laptux.backends.generic.sensors import read_sensors
from laptux.core import doctor, plugins, registry
from laptux.core.device import DeviceInfo, device_info
from laptux.core.model import END_THRESHOLD
from laptux.core.privileged import EXIT_OK
from laptux.vendors import asus
from tests.helpers import FakeMachineTest


class Vendor(unittest.TestCase):
    def test_matches_asus(self):
        for name in ("ASUSTeK COMPUTER INC.", "ASUSTeK Computer Inc."):
            self.assertTrue(asus.VENDOR.matches(name), name)
        self.assertFalse(asus.VENDOR.matches("Acer"))
        self.assertIn("asus", [p.VENDOR.id for p in plugins.vendor_plugins()])

    def test_naming(self):
        cases = [
            (("ROG Zephyrus G14 GA403UV_GA403UV", "GA403UV"), ("ASUS ROG Zephyrus G14 GA403UV", "GA403UV", "rog")),
            (("ASUS TUF Gaming F15 FX506HM_FX506HM", "FX506HM"), ("ASUS TUF Gaming F15 FX506HM", "FX506HM", "tuf")),
            (("Vivobook_ASUSLaptop X1502ZA_X1502ZA", "X1502ZA"), ("ASUS Vivobook X1502ZA", "X1502ZA", "vivobook")),
            (("Zenbook UX3402ZA_UX3402ZA", "UX3402ZA"), ("ASUS Zenbook UX3402ZA", "UX3402ZA", "zenbook")),
            (("ProArt P16 H7606WI", "H7606WI"), ("ASUS ProArt P16 H7606WI", "H7606WI", "asus")),
        ]
        for (product, board), expected in cases:
            with self.subTest(product):
                info = DeviceInfo(vendor="ASUSTeK COMPUTER INC.", product_name=product, board_name=board)
                self.assertEqual((info.display_name, info.machine_type, info.series), expected)


class Vivobook(FakeMachineTest):
    """No asusd and no supergfxd: the generic backends."""

    profile = "vivobook"

    def test_generic_backends(self):
        self.assertIsInstance(registry.resolve(END_THRESHOLD), ChargeEndThreshold)
        self.assertIsInstance(registry.resolve("power.profile"), PlatformProfile)
        self.assertIsInstance(registry.resolve("keyboard.backlight"), KbdBacklightSysfs)
        self.assertIsNone(registry.resolve("gpu.mode"))
        self.assertEqual(helper.main(["set", END_THRESHOLD, "80"]), EXIT_OK)
        self.assertEqual(self.read("/sys/class/power_supply/BAT0/charge_control_end_threshold"), "80")
        self.assertEqual(helper.main(["set", "power.profile", "quiet"]), EXIT_OK)
        self.assertEqual(self.read("/sys/firmware/acpi/platform_profile"), "quiet")

    def test_device_and_sensors(self):
        dev = device_info()
        self.assertEqual((dev.vendor_id, dev.series, dev.machine_type, dev.display_name),
                         ("asus", "vivobook", "X1502ZA", "ASUS Vivobook X1502ZA"))
        self.assertIn("ASUS · cpu_fan", [r.label for r in read_sensors()])
        self.assertFalse([c for c in doctor.run_checks() if "asus-wmi" in c.title])


class RogZephyrusG14(FakeMachineTest):
    profile = "rog-zephyrus-g14"

    def test_device(self):
        dev = device_info()
        self.assertEqual((dev.vendor_id, dev.series, dev.machine_type, dev.display_name),
                         ("asus", "rog", "GA403UV", "ASUS ROG Zephyrus G14 GA403UV"))

    def test_missing_driver_shows_on_the_dashboard(self):
        shutil.rmtree(self.path("/sys/module/asus_wmi"))
        notices = [c for c in doctor.notices() if c.title == "The asus-wmi driver is not loaded"]
        self.assertEqual(len(notices), 1)
        self.assertTrue(notices[0].url.endswith("vendors/asus.md"))


if __name__ == "__main__":
    unittest.main()
