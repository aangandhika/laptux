"""HP plugin (PK-V02): OMEN and Victus laptops through the hp-wmi driver."""

import shutil
import unittest

from laptux import helper
from laptux.backends.generic.power import PlatformProfile, PowerProfilesDaemon
from laptux.backends.generic.sensors import read_sensors
from laptux.core import doctor, plugins, registry
from laptux.core.device import DeviceInfo, device_info
from laptux.core.privileged import EXIT_OK
from laptux.vendors import hp
from tests.helpers import FakeMachineTest


class Vendor(unittest.TestCase):
    def test_matches_hp(self):
        for name in ("HP", "Hewlett-Packard"):
            self.assertTrue(hp.VENDOR.matches(name), name)
        self.assertFalse(hp.VENDOR.matches("LENOVO"))
        self.assertIn("hp", [p.VENDOR.id for p in plugins.vendor_plugins()])

    def test_naming(self):
        cases = [
            (DeviceInfo(vendor="HP", product_name="Victus by HP Laptop 16-d1xxx", board_name="8A26"),
             ("Victus by HP Laptop 16-d1xxx", "8A26", "victus")),
            (DeviceInfo(vendor="HP", product_name="OMEN by HP Gaming Laptop 16-wf1xxx", board_name="8C77"),
             ("OMEN by HP Gaming Laptop 16-wf1xxx", "8C77", "omen")),
            (DeviceInfo(vendor="HP", product_name="HP EliteBook 840 G10", board_name="8B41"),
             ("HP EliteBook 840 G10", "8B41", "hp")),
            (DeviceInfo(vendor="Hewlett-Packard", product_name="Pavilion 15", board_name=""),
             ("HP Pavilion 15", "", "hp")),
        ]
        for info, (display, machine_type, series) in cases:
            self.assertEqual((info.display_name, info.machine_type, info.series), (display, machine_type, series))


class Victus16(FakeMachineTest):
    profile = "victus-16-d1"

    def test_power_modes_and_fans_through_the_generic_backends(self):
        feature = registry.resolve("power.profile")
        self.assertIsInstance(feature, PlatformProfile)
        self.assertEqual([c.value for c in feature.choices()], ["quiet", "balanced", "performance"])
        self.assertEqual(helper.main(["set", "power.profile", "quiet"]), EXIT_OK)
        self.assertEqual(self.read("/sys/firmware/acpi/platform_profile"), "quiet")
        labels = [r.label for r in read_sensors()]
        self.assertIn("HP · fan 1", labels)
        self.assertIn("HP · fan 2", labels)

    def test_device_and_checks(self):
        dev = device_info()
        self.assertEqual((dev.vendor_id, dev.machine_type, dev.series), ("hp", "8A26", "victus"))
        self.assertFalse([c for c in doctor.notices() if "hp-wmi" in c.title])

    def test_missing_driver_shows_on_the_dashboard(self):
        shutil.rmtree(self.path("/sys/module/hp_wmi"))
        notice = next(c for c in doctor.notices() if "hp-wmi" in c.title)
        self.assertTrue(notice.url.endswith("docs/vendors/hp.md"))


class Omen16(FakeMachineTest):
    profile = "omen-16-wf1"

    def test_power_profiles_daemon_and_board_data_modes(self):
        self.assertIsInstance(registry.resolve("power.profile"), PowerProfilesDaemon)
        self.assertIn("low-power", self.read("/sys/firmware/acpi/platform_profile_choices"))
        self.assertEqual(device_info().display_name, "OMEN by HP Gaming Laptop 16-wf1xxx")


if __name__ == "__main__":
    unittest.main()
