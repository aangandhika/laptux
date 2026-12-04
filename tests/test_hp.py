"""HP plugin (PK-V02): OMEN and Victus laptops through the hp-wmi driver."""

import os
import shutil
import unittest

from laptux import helper
from laptux.backends.generic.power import PlatformProfile, PowerProfilesDaemon
from laptux.backends.generic.sensors import read_sensors
from laptux.core import doctor, manifest, plugins, registry, report, state
from laptux.core.device import DeviceInfo, device_info
from laptux.core.features import EXPERIMENTAL
from laptux.core.privileged import EXIT_INVALID, EXIT_OK, EXIT_UNSUPPORTED
from laptux.vendors import hp
from laptux.vendors.hp.backends import MaxFanSpeed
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


PWM = "/sys/devices/platform/hp-wmi/hwmon/hwmon4/pwm1_enable"


class MaximumFanSpeed(FakeMachineTest):
    profile = "omen-16-wf1"

    def test_experimental_only(self):
        self.assertIsNone(registry.resolve("fan.boost"))
        feature = registry.resolve("fan.boost", experimental=True)
        self.assertIsInstance(feature, MaxFanSpeed)
        self.assertEqual(feature.tier, EXPERIMENTAL)
        self.assertIs(feature.get(), False)

    def test_helper_writes_maximum_and_automatic(self):
        self.assertEqual(helper.main(["set", "fan.boost", "on"]), EXIT_UNSUPPORTED)  # switch off
        self.assertEqual(helper.main(["set", "--experimental", "fan.boost", "on"]), EXIT_OK)
        self.assertEqual(self.read(PWM), "0")
        self.assertEqual(helper.main(["set", "--experimental", "fan.boost", "off"]), EXIT_OK)
        self.assertEqual(self.read(PWM), "2")
        self.assertEqual(helper.main(["set", "--experimental", "fan.boost", "1"]), EXIT_OK)  # "1" means on here
        self.assertEqual(self.read(PWM), "0")
        self.assertEqual(helper.main(["set", "--experimental", "fan.boost", "manual"]), EXIT_INVALID)
        self.assertEqual(state.load()["settings"], {})

    def test_manual_mode_is_an_unknown_state(self):
        self.write(PWM, "1")  # another tool chose manual speeds
        feature = registry.resolve("fan.boost", experimental=True)
        self.assertIsNotNone(feature)
        self.assertIsNone(feature.get())

    def test_no_fans_no_setting(self):
        os.unlink(self.path(PWM))  # the driver hides pwm1_enable when no fan is usable
        self.assertIsNone(registry.resolve("fan.boost", experimental=True))

    def test_capture_keeps_what_the_backend_reads(self):
        files, _dirs, _links = report.collect()
        for name in ("name", "pwm1_enable"):
            self.assertIn(f"/sys/devices/platform/hp-wmi/hwmon/hwmon4/{name}", files)

    def test_manifest_allows_only_the_hp_device(self):
        from laptux.helper.main import _write

        feature = registry.resolve("fan.boost", experimental=True)
        self.write("/sys/class/hwmon/hwmon1/pwm1_enable", "2")
        feature._attr = lambda: self.path("/sys/class/hwmon/hwmon1/pwm1_enable")  # coretemp, not hp
        with self.assertRaises(manifest.ManifestError):
            _write(feature, True)


class Omen16(FakeMachineTest):
    profile = "omen-16-wf1"

    def test_power_profiles_daemon_and_board_data_modes(self):
        self.assertIsInstance(registry.resolve("power.profile"), PowerProfilesDaemon)
        self.assertIn("low-power", self.read("/sys/firmware/acpi/platform_profile_choices"))
        self.assertEqual(device_info().display_name, "OMEN by HP Gaming Laptop 16-wf1xxx")


if __name__ == "__main__":
    unittest.main()
