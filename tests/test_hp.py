"""HP plugin (PK-V02): OMEN and Victus laptops through the hp-wmi driver."""

import unittest

from laptux.core import plugins
from laptux.core.device import DeviceInfo
from laptux.vendors import hp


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


if __name__ == "__main__":
    unittest.main()
