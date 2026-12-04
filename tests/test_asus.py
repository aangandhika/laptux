"""ASUS plugin (PK-V05): asusd and supergfxd over D-Bus when they run, the generic backends otherwise."""

import unittest

from laptux.core import plugins
from laptux.core.device import DeviceInfo
from laptux.vendors import asus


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


if __name__ == "__main__":
    unittest.main()
