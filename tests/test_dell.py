"""Dell plugin (PK-V03): Alienware and Dell G laptops through the alienware-wmi driver."""

import os
import shutil
import unittest

from laptux import helper
from laptux.backends.generic.battery import ChargeTypes
from laptux.backends.generic.power import PlatformProfile, PowerProfilesDaemon
from laptux.backends.generic.sensors import read_sensors
from laptux.core import devices, doctor, plugins, registry
from laptux.core.device import DeviceInfo, device_info, system_info
from laptux.core.privileged import EXIT_OK
from laptux.vendors import dell
from tests.helpers import FakeMachineTest
from tools.extract_strings import device_strings

AWCC_M16 = ("/sys/devices/platform/PNP0C14:00/wmi_bus/wmi_bus-PNP0C14:00/A70591CE-A997-11DA-B012-B622A1EF5492-1"
            "/hwmon/hwmon5")
AWCC_G15 = ("/sys/devices/platform/PNP0C14:01/wmi_bus/wmi_bus-PNP0C14:01/A70591CE-A997-11DA-B012-B622A1EF5492-7"
            "/hwmon/hwmon4")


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


class AlienwareM16(FakeMachineTest):
    profile = "alienware-m16"

    def test_power_modes_with_g_mode(self):
        feature = registry.resolve("power.profile")
        self.assertIsInstance(feature, PlatformProfile)
        choices = [(c.value, c.label) for c in feature.choices()]
        self.assertEqual(choices, [("low-power", "Low power"), ("quiet", "Quiet"), ("cool", "Cool"),
                                   ("balanced", "Balanced"), ("performance", "G-Mode")])
        self.assertEqual(helper.main(["set", "power.profile", "performance"]), EXIT_OK)
        self.assertEqual(self.read("/sys/firmware/acpi/platform_profile"), "performance")
        self.assertEqual(feature.describe_value("performance"), "G-Mode")

    def test_sensors(self):
        labels = [r.label for r in read_sensors()]
        for label in ("Dell · CPU", "Dell · GPU", "Dell · CPU Fan 1", "Dell · CPU Fan 2", "Dell · GPU Fan 1",
                      "Dell · GPU Fan 2"):
            self.assertIn(label, labels)

    def test_device_and_checks(self):
        dev = device_info()
        self.assertEqual((dev.vendor_id, dev.series, dev.display_name), ("dell", "alienware", "Alienware m16 R1"))
        self.assertTrue(dell.support.awcc_found())
        self.assertFalse([c for c in doctor.run_checks() if "alienware-wmi" in c.title])


class G15(FakeMachineTest):
    profile = "g15"

    def test_power_modes_behind_power_profiles_daemon(self):
        feature = registry.resolve("power.profile")
        self.assertIsInstance(feature, PowerProfilesDaemon)
        self.assertEqual([c.label for c in feature.choices()], ["Quiet", "Balanced", "G-Mode"])

    def test_dell_charging_modes_are_generic(self):
        feature = registry.resolve("battery.charge_mode")
        self.assertIsInstance(feature, ChargeTypes)
        self.assertEqual([c.value for c in feature.choices()], ["standard", "rapid", "adaptive", "custom", "trickle"])
        self.assertEqual(feature.get(), "custom")
        self.assertEqual(helper.main(["set", "battery.charge_mode", "adaptive"]), EXIT_OK)
        self.assertIn("[Adaptive]", self.read("/sys/class/power_supply/BAT0/charge_types"))

    def test_sensors(self):
        labels = [r.label for r in read_sensors()]
        self.assertIn("Dell · CPU Fan", labels)
        self.assertIn("Dell · GPU Fan", labels)

    def test_device(self):
        dev = device_info()
        self.assertEqual((dev.vendor_id, dev.series, dev.display_name), ("dell", "dell-g", "Dell G15 5530"))

    def test_missing_driver_shows_on_the_dashboard(self):
        shutil.rmtree(self.path("/sys/module/alienware_wmi"))
        notices = [c for c in doctor.notices() if c.title == "The alienware-wmi driver is not loaded"]
        self.assertEqual(len(notices), 1)
        self.assertTrue(notices[0].url.endswith("vendors/dell.md"))

    def test_model_unknown_to_the_driver(self):
        os.unlink(self.path("/sys/class/platform-profile/platform-profile-0/name"))
        os.unlink(self.path(AWCC_G15 + "/name"))
        titles = {c.title: c for c in doctor.run_checks()}
        check = titles["No power modes or fan boost from alienware-wmi"]
        self.assertEqual(check.level, doctor.INFO)
        self.assertNotIn(check.title, [c.title for c in doctor.notices()])  # diagnostics only


class OtherDell(FakeMachineTest):
    profile = "generic-only"

    def test_no_dell_checks_outside_alienware_and_dell_g(self):
        dev = DeviceInfo(vendor="Dell Inc.", product_name="XPS 13 9340")
        self.assertEqual(dell.checks(dev, system_info(), {}), [])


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
