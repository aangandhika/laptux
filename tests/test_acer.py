"""Acer plugin (PK-V04): Predator and Nitro laptops through acer-wmi, acer-wmi-battery and Linuwu-Sense."""

import unittest

from laptux.core import plugins
from laptux.core.device import DeviceInfo
from laptux.vendors import acer


class Vendor(unittest.TestCase):
    def test_matches_acer(self):
        self.assertTrue(acer.VENDOR.matches("Acer"))
        self.assertFalse(acer.VENDOR.matches("ASUSTeK COMPUTER INC."))
        self.assertIn("acer", [p.VENDOR.id for p in plugins.vendor_plugins()])

    def test_naming(self):
        cases = [
            ("Predator PH16-71", "Acer Predator PH16-71", "predator"),
            ("Predator PHN16-72", "Acer Predator PHN16-72", "predator"),
            ("Nitro AN515-58", "Acer Nitro AN515-58", "nitro"),
            ("Swift SF314-34", "Acer Swift SF314-34", "acer"),
        ]
        for product, display, series in cases:
            with self.subTest(product):
                info = DeviceInfo(vendor="Acer", product_name=product)
                self.assertEqual((info.display_name, info.series, info.machine_type), (display, series, ""))


class AcerNames(unittest.TestCase):
    def test_power_modes_of_predator_and_nitro(self):
        for product in ("Predator PH16-71", "Nitro AN515-58", "Nitro ANV15-51"):
            with self.subTest(product):
                entries = acer.DEVICES.devices_for(DeviceInfo(product_name=product))
                choices = entries[0].labels["power.profile"]["choices"]
                self.assertEqual({v: names[0] for v, names in choices.items()},
                                 {"low-power": "Eco", "power-saver": "Eco", "balanced-performance": "Performance",
                                  "performance": "Turbo"})
        self.assertEqual(acer.DEVICES.devices_for(DeviceInfo(product_name="Swift SF314-34")), [])

    def test_health_mode(self):
        label, description = acer.LABELS["battery.charge_mode"]["choices"]["conservation"]
        self.assertEqual(label, "Limit to 80%")
        self.assertIn("80%", description)


if __name__ == "__main__":
    unittest.main()
