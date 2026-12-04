"""Dell plugin (PK-V03): Alienware and Dell G laptops through the alienware-wmi driver."""

import unittest

from laptux.core import devices, plugins
from laptux.core.device import DeviceInfo
from laptux.vendors import dell
from tools.extract_strings import device_strings


class Vendor(unittest.TestCase):
    def test_matches_dell_and_alienware(self):
        for name in ("Dell Inc.", "Alienware"):
            self.assertTrue(dell.VENDOR.matches(name), name)
        self.assertFalse(dell.VENDOR.matches("HP"))
        self.assertIn("dell", [p.VENDOR.id for p in plugins.vendor_plugins()])

    def test_naming(self):
        cases = [
            (DeviceInfo(vendor="Alienware", product_name="Alienware m16 R1"), ("Alienware m16 R1", "alienware")),
            (DeviceInfo(vendor="Dell Inc.", product_name="Dell G15 5530"), ("Dell G15 5530", "dell-g")),
            (DeviceInfo(vendor="Dell Inc.", product_name="G3 3590"), ("Dell G3 3590", "dell-g")),
            (DeviceInfo(vendor="Dell Inc.", product_name="G5 5500"), ("Dell G5 5500", "dell-g")),
            (DeviceInfo(vendor="Dell Inc.", product_name="XPS 13 9340"), ("Dell XPS 13 9340", "dell")),
            (DeviceInfo(vendor="Alienware", product_name="Area-51m"), ("Alienware Area-51m", "alienware")),
        ]
        for info, (display, series) in cases:
            with self.subTest(info.product_name):
                self.assertEqual((info.display_name, info.series, info.machine_type), (display, series, ""))


class GMode(unittest.TestCase):
    """devices.toml names the performance choice "G-Mode" on the models the driver gives G-Mode."""

    def models(self, name: str) -> list[str]:
        return [d.name for d in dell.DEVICES.devices_for(DeviceInfo(product_name=name))]

    def test_models_with_g_mode(self):
        for name in ("Dell G15 5530", "Dell G16 7630", "G3 3590", "G5 5500", "Alienware m16 R1", "Alienware m18 R2",
                     "Alienware x16 R2", "Alienware 16 Aurora AC16250", "Alienware 18 Area-51 AA18250"):
            with self.subTest(name):
                self.assertEqual(self.models(name), ["Alienware and Dell G with G-Mode"])

    def test_models_without_g_mode(self):
        for name in ("Alienware m16 R1 AMD", "Alienware m16 R2", "Alienware m15 R7", "Alienware x17 R2", "G7 7590",
                     "XPS 13 9340"):
            with self.subTest(name):
                self.assertEqual(self.models(name), [])

    def test_label(self):
        entry = dell.DEVICES.devices_for(DeviceInfo(product_name="Dell G15 5530"))[0]
        self.assertEqual(entry.labels["power.profile"]["choices"]["performance"][0], "G-Mode")


class DevicesToml(unittest.TestCase):
    def test_a_field_may_list_several_patterns(self):
        data = devices.parse({"device": [{"name": "x", "match": {"product_name": ["A *", "B 1"]}}]})
        found = [bool(data.devices_for(DeviceInfo(product_name=name))) for name in ("a 5", "B 1", "B 12", "C")]
        self.assertEqual(found, [True, True, False, False])

    def test_labels_are_extracted_for_translation(self):
        texts = device_strings({"notes": ["A note."], "labels": {"power.profile": {
            "subtitle": "Sub.", "choices": {"performance": ["G-Mode", "Fast."]}}}})
        self.assertEqual(texts, ["A note.", "Sub.", "G-Mode", "Fast."])


if __name__ == "__main__":
    unittest.main()
