"""Samsung plugin (PK-V01): Galaxy Books through the samsung-galaxybook driver."""

import unittest

from laptux.core import plugins
from laptux.core.device import DeviceInfo
from laptux.vendors import samsung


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


if __name__ == "__main__":
    unittest.main()
