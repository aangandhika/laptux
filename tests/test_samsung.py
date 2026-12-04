"""Samsung plugin (PK-V01): Galaxy Books through the samsung-galaxybook driver."""

import os
import shutil
import unittest

from laptux import helper
from laptux.backends.generic.devices import KbdBacklightSysfs
from laptux.backends.generic.power import PlatformProfile
from laptux.core import doctor, plugins, registry
from laptux.core.device import DeviceInfo, device_info
from laptux.core.model import END_THRESHOLD, START_THRESHOLD
from laptux.core.privileged import EXIT_OK
from laptux.vendors import samsung
from tests.helpers import FakeMachineTest


def galaxy_book(**fields) -> DeviceInfo:
    values = {"vendor": "SAMSUNG ELECTRONICS CO., LTD.", "product_name": "960XGL",
              "product_family": "Galaxy Book4 Ultra"}
    values.update(fields)
    return DeviceInfo(**values)


class Vendor(unittest.TestCase):
    def test_matches_samsung_only(self):
        self.assertTrue(samsung.VENDOR.matches("SAMSUNG ELECTRONICS CO., LTD."))
        self.assertTrue(samsung.VENDOR.matches("Samsung Electronics Co., Ltd."))
        self.assertFalse(samsung.VENDOR.matches("LENOVO"))
        self.assertIn("samsung", [p.VENDOR.id for p in plugins.vendor_plugins()])

    def test_naming(self):
        dev = galaxy_book()
        self.assertEqual(dev.model, "Galaxy Book4 Ultra")
        self.assertEqual(dev.machine_type, "960XGL")
        self.assertEqual(dev.series, "galaxybook")
        self.assertEqual(dev.display_name, "Samsung Galaxy Book4 Ultra")

    def test_naming_without_a_family(self):
        dev = galaxy_book(product_family="")
        self.assertEqual(dev.display_name, "Samsung 960XGL")
        self.assertEqual(dev.machine_type, "")
        self.assertEqual(dev.series, "samsung")


class GalaxyBook4Ultra(FakeMachineTest):
    profile = "galaxy-book4-ultra"

    def test_device(self):
        dev = device_info()
        self.assertEqual(dev.vendor_id, "samsung")
        self.assertEqual(dev.display_name, "Samsung Galaxy Book4 Ultra")
        self.assertEqual(dev.machine_type, "960XGL")

    def test_standard_interfaces_through_the_generic_backends(self):
        found = {f.id: f for f in registry.detect(experimental=True)}
        self.assertIsInstance(found["power.profile"], PlatformProfile)
        self.assertIsInstance(found["keyboard.backlight"], KbdBacklightSysfs)
        self.assertEqual(found[END_THRESHOLD].get(), 80)
        self.assertNotIn(START_THRESHOLD, found)  # the driver has no start threshold

    def test_samsung_names_keep_every_power_mode_apart(self):
        feature = registry.resolve("power.profile")
        labels = [c.label for c in feature.choices()]
        self.assertEqual(labels, ["Silent", "Quiet", "Optimized", "High performance"])
        self.assertIn("Fn+F11", feature.subtitle)
        self.assertEqual(helper.main(["set", "power.profile", "low-power"]), EXIT_OK)
        self.assertEqual(self.read("/sys/firmware/acpi/platform_profile"), "low-power")

    def test_samsung_hints(self):
        self.assertIn("Battery Saver", registry.resolve(END_THRESHOLD).subtitle)
        self.assertIn("Fn+F9", registry.resolve("keyboard.backlight").subtitle)

    def test_missing_driver_shows_on_the_dashboard(self):
        self.assertFalse([c for c in doctor.notices() if "samsung-galaxybook" in c.title])
        shutil.rmtree(self.path("/sys/module/samsung_galaxybook"))
        notice = next(c for c in doctor.notices() if "samsung-galaxybook" in c.title)
        self.assertEqual(notice.level, doctor.WARN)
        self.assertTrue(notice.url.endswith("docs/vendors/samsung.md"))
        self.assertTrue(os.path.isdir(self.path("/sys/class/firmware-attributes/samsung-galaxybook/attributes")))


if __name__ == "__main__":
    unittest.main()
