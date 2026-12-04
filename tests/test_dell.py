"""Dell plugin (PK-V03): Alienware and Dell G laptops through the alienware-wmi driver."""

import os
import shutil
import unittest
from unittest import mock

from laptux import helper
from laptux.backends.generic.battery import ChargeTypes
from laptux.backends.generic.power import PlatformProfile, PowerProfilesDaemon
from laptux.backends.generic.sensors import read_sensors
from laptux.core import devices, doctor, manifest, plugins, registry, report, state
from laptux.core.device import DeviceInfo, device_info, system_info
from laptux.core.features import RANGE, STABLE
from laptux.core.model import END_THRESHOLD
from laptux.core.privileged import EXIT_INVALID, EXIT_OK
from laptux.vendors import dell
from laptux.vendors.dell.backends import CpuFanBoost, GpuFanBoost, to_percent, to_raw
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


class FanBoost(FakeMachineTest):
    """fan.cpu_boost and fan.gpu_boost on the m16: two CPU fans (fan1, fan3) and two GPU fans (fan2, fan4)."""

    profile = "alienware-m16"

    def boosts(self) -> list[str]:
        return [self.read(f"{AWCC_M16}/fan{n}_boost") for n in (1, 2, 3, 4)]

    def test_one_setting_per_fan_role(self):
        cpu, gpu = registry.resolve("fan.cpu_boost"), registry.resolve("fan.gpu_boost")
        self.assertIsInstance(cpu, CpuFanBoost)
        self.assertIsInstance(gpu, GpuFanBoost)
        for feature in (cpu, gpu):
            self.assertEqual((feature.kind, feature.tier, feature.persist), (RANGE, STABLE, False))
            self.assertEqual(feature.bounds(), (0, 100, 5))
            self.assertEqual(feature.get(), 0)
        self.assertEqual(cpu.describe_value(50), "50%")

    def test_helper_writes_every_fan_of_the_role(self):
        self.assertEqual(helper.main(["set", "fan.cpu_boost", "50"]), EXIT_OK)
        self.assertEqual(self.boosts(), ["128", "0", "128", "0"])
        self.assertEqual(helper.main(["set", "fan.gpu_boost", "100"]), EXIT_OK)
        self.assertEqual(self.boosts(), ["128", "255", "128", "255"])
        self.assertEqual(registry.resolve("fan.cpu_boost").get(), 50)
        self.assertEqual(helper.main(["set", "fan.gpu_boost", "0"]), EXIT_OK)
        self.assertEqual(self.boosts(), ["128", "0", "128", "0"])
        self.assertEqual(state.load()["settings"], {})  # never restored at boot

    def test_values_outside_0_to_100_are_refused(self):
        for value in ("101", "-5", "255", "fast", "50.5"):
            with self.subTest(value):
                self.assertEqual(helper.main(["set", "fan.cpu_boost", value]), EXIT_INVALID)
        self.assertEqual(self.boosts(), ["0", "0", "0", "0"])
        feature = registry.resolve("fan.cpu_boost")
        manifest.check_value(feature, 100)
        for value in (101, -1, True, "50"):
            with self.subTest(value), self.assertRaises(manifest.ManifestError):
                manifest.check_value(feature, value)

    def test_manifest_allows_only_the_alienware_wmi_device(self):
        from laptux.helper.main import _write

        feature = registry.resolve("fan.cpu_boost")
        self.write("/sys/class/hwmon/hwmon1/fan1_boost", "0")  # coretemp, not alienware_wmi
        self.write("/sys/class/hwmon/hwmon1/fan1_label", "CPU Fan")
        with mock.patch("laptux.vendors.dell.backends.boost_files", return_value=[
                self.path("/sys/class/hwmon/hwmon1/fan1_boost")]), self.assertRaises(manifest.ManifestError):
            _write(feature, 100)
        self.assertEqual(self.read("/sys/class/hwmon/hwmon1/fan1_boost"), "0")

    def test_fans_of_one_role_that_disagree_show_the_highest(self):
        self.write(f"{AWCC_M16}/fan3_boost", "255")  # another tool
        self.assertEqual(registry.resolve("fan.cpu_boost").get(), 100)

    def test_fan_labels_of_linux_6_16(self):
        for number, label in ((1, "Processor Fan"), (2, "Video Fan"), (3, "Shared Fan"), (4, "Independent Fan")):
            self.write(f"{AWCC_M16}/fan{number}_label", label)
        self.assertEqual(helper.main(["set", "fan.cpu_boost", "100"]), EXIT_OK)
        self.assertEqual(helper.main(["set", "fan.gpu_boost", "20"]), EXIT_OK)
        self.assertEqual(self.boosts(), ["255", "51", "0", "0"])  # fans of other roles are left alone

    def test_no_fan_of_a_role_no_setting(self):
        for number in (2, 4):
            self.write(f"{AWCC_M16}/fan{number}_label", "Unknown Fan")
        self.assertIsNotNone(registry.resolve("fan.cpu_boost"))
        self.assertIsNone(registry.resolve("fan.gpu_boost"))

    def test_percent_and_driver_values(self):
        self.assertEqual([to_percent(to_raw(p)) for p in range(101)], list(range(101)))
        self.assertEqual((to_raw(0), to_raw(100), to_percent(300), to_percent(-1)), (0, 255, 100, 0))

    def test_capture_keeps_what_the_backends_read(self):
        files, _dirs, _links = report.collect()
        wmi = [path for path in files if path.startswith("/sys/bus/wmi/devices/A70591CE-A997-11DA-B012-B622A1EF5492")]
        for name in ("name", "fan1_label", "fan1_boost", "fan4_boost"):
            self.assertTrue(any(path.endswith(f"/hwmon5/{name}") for path in wmi), name)


class G15(FakeMachineTest):
    profile = "g15"

    def test_fan_boost(self):
        self.assertEqual(helper.main(["set", "fan.gpu_boost", "100"]), EXIT_OK)
        self.assertEqual((self.read(f"{AWCC_G15}/fan1_boost"), self.read(f"{AWCC_G15}/fan2_boost")), ("0", "255"))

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


class Latitude7440(FakeMachineTest):
    """A business Latitude: no AWCC; dell-laptop charging through the generic backends (PK-V06)."""

    profile = "latitude-7440"

    def test_charging_modes_and_thresholds(self):
        from laptux.core.model import START_THRESHOLD

        mode = registry.resolve("battery.charge_mode")
        self.assertIsInstance(mode, ChargeTypes)
        self.assertEqual(mode.get(), "custom")
        self.assertEqual((registry.resolve(START_THRESHOLD).get(), registry.resolve(END_THRESHOLD).get()), (50, 80))
        self.assertEqual(helper.main(["set", END_THRESHOLD, "90"]), EXIT_OK)
        self.assertEqual(self.read("/sys/class/power_supply/BAT0/charge_control_end_threshold"), "90")

    def test_device(self):
        dev = device_info()
        self.assertEqual((dev.vendor_id, dev.series, dev.display_name), ("dell", "dell", "Dell Latitude 7440"))
        self.assertIsNone(registry.resolve("fan.cpu_boost"))
        self.assertFalse([c for c in doctor.run_checks() if "alienware" in c.title.lower()])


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
