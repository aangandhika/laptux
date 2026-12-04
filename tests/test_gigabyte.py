"""Gigabyte plugin (PK-V10): AERO and AORUS laptops through the out-of-tree gigabyte-laptop-wmi."""

import unittest
from types import SimpleNamespace

from laptux.core import plugins
from laptux.core.device import DeviceInfo
from laptux.vendors import gigabyte


class Vendor(unittest.TestCase):
    def test_matches_gigabyte(self):
        self.assertTrue(gigabyte.VENDOR.matches("GIGABYTE"))
        self.assertFalse(gigabyte.VENDOR.matches("ASUSTeK COMPUTER INC."))
        self.assertIn("gigabyte", [p.VENDOR.id for p in plugins.vendor_plugins()])

    def test_naming(self):
        cases = [
            (("AORUS 16X ASG", "AORUS"), ("AORUS 16X ASG", "aorus")),
            (("AERO 16 XE5", "AERO"), ("AERO 16 XE5", "aero")),
            (("AERO 16X", "GIGABYTE AERO"), ("AERO 16X", "aero")),
            (("G6X 9KG", "GIGABYTE GAMING"), ("Gigabyte G6X 9KG", "gaming")),
            (("U4 UD", "U4"), ("Gigabyte U4 UD", "gigabyte")),
        ]
        for (product, family), (display, series) in cases:
            with self.subTest(product):
                info = DeviceInfo(vendor="GIGABYTE", product_name=product, product_family=family)
                self.assertEqual((info.display_name, info.series, info.machine_type), (display, series, ""))


class ModuleCheck(unittest.TestCase):
    def test_points_to_the_module_when_it_is_missing(self):
        aorus = DeviceInfo(vendor="GIGABYTE", product_name="AORUS 16X ASG", product_family="AORUS")
        found = gigabyte.checks(aorus, SimpleNamespace(modules=["i915"]), {})
        self.assertEqual([c.title for c in found], ["gigabyte-laptop-wmi adds more settings"])
        self.assertTrue(found[0].url.endswith("vendors/gigabyte.md"))  # also on the dashboard
        for module in ("aorus_laptop", "gigabyte_laptop"):
            self.assertEqual(gigabyte.checks(aorus, SimpleNamespace(modules=[module]), {}), [])
        other = DeviceInfo(vendor="GIGABYTE", product_name="U4 UD", product_family="U4")
        self.assertEqual(gigabyte.checks(other, SimpleNamespace(modules=[]), {}), [])


if __name__ == "__main__":
    unittest.main()
