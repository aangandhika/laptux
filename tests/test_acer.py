"""Acer plugin (PK-V04): Predator and Nitro laptops through acer-wmi, acer-wmi-battery and Linuwu-Sense."""

import os
import shutil
import unittest
from unittest import mock

from laptux import helper
from laptux.backends.generic.battery import ChargeTypes
from laptux.backends.generic.power import PlatformProfile, PowerProfilesDaemon
from laptux.backends.generic.sensors import read_sensors
from laptux.core import doctor, manifest, plugins, registry, report, state
from laptux.core.device import DeviceInfo, device_info
from laptux.core.features import EXPERIMENTAL, STABLE
from laptux.core.privileged import EXIT_INVALID, EXIT_OK, EXIT_UNSUPPORTED
from laptux.vendors import acer
from laptux.vendors.acer.backends import TurboFans
from laptux.vendors.acer.linuwu import BatteryLimiter, FanSpeed
from tests.helpers import FakeMachineTest

ACER_HWMON = "/sys/devices/platform/acer-wmi/hwmon/hwmon5"  # nitro-5
SENSE = "/sys/devices/platform/acer-wmi/predator_sense"  # predator-helios-16 (Linuwu-Sense)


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


class Nitro5(FakeMachineTest):
    """Mainline acer-wmi and acer-wmi-battery (Linux 7.4) with power-profiles-daemon."""

    profile = "nitro-5"

    def test_power_modes_with_acer_names(self):
        feature = registry.resolve("power.profile")
        self.assertIsInstance(feature, PowerProfilesDaemon)
        self.assertEqual([c.label for c in feature.choices()], ["Eco", "Balanced", "Turbo"])

    def test_health_mode_through_charge_types(self):
        feature = registry.resolve("battery.charge_mode")
        self.assertIsInstance(feature, ChargeTypes)
        self.assertEqual([(c.value, c.label) for c in feature.choices()],
                         [("standard", "Standard"), ("conservation", "Limit to 80%")])
        self.assertEqual(helper.main(["set", "battery.charge_mode", "conservation"]), EXIT_OK)
        self.assertEqual(self.read("/sys/class/power_supply/BAT1/charge_types"), "Standard [Long_Life]")

    def test_sensors(self):
        labels = [r.label for r in read_sensors()]
        for label in ("Acer · CPU", "Acer · GPU", "Acer · 3", "Acer · CPU fan", "Acer · GPU fan"):
            self.assertIn(label, labels)

    def test_device_and_checks(self):
        dev = device_info()
        self.assertEqual((dev.vendor_id, dev.series, dev.display_name), ("acer", "nitro", "Acer Nitro AN515-58"))
        self.assertTrue(acer.support.acer_power_modes())
        self.assertFalse([c for c in doctor.run_checks() if "acer-wmi" in c.title])

    def test_missing_driver_shows_on_the_dashboard(self):
        shutil.rmtree(self.path("/sys/module/acer_wmi"))
        notices = [c for c in doctor.notices() if c.title == "The acer-wmi driver is not loaded"]
        self.assertEqual(len(notices), 1)
        self.assertTrue(notices[0].url.endswith("vendors/acer.md"))

    def test_model_unknown_to_the_driver(self):
        os.unlink(self.path("/sys/class/platform-profile/platform-profile-0/name"))
        check = {c.title: c for c in doctor.run_checks()}["No power modes from acer-wmi"]
        self.assertEqual(check.level, doctor.INFO)
        self.assertNotIn(check.title, [c.title for c in doctor.notices()])


class TurboFanMode(FakeMachineTest):
    """fan.boost on pwm1_enable/pwm2_enable of the acer hwmon device (Linux 6.19+)."""

    profile = "nitro-5"

    def enables(self) -> tuple[str, str]:
        return self.read(f"{ACER_HWMON}/pwm1_enable"), self.read(f"{ACER_HWMON}/pwm2_enable")

    def test_stable_and_not_persistent(self):
        feature = registry.resolve("fan.boost")
        self.assertIsInstance(feature, TurboFans)
        self.assertEqual((feature.tier, feature.persist), (STABLE, False))
        self.assertIs(feature.get(), False)

    def test_helper_writes_turbo_and_automatic_on_both_fans(self):
        self.assertEqual(helper.main(["set", "fan.boost", "on"]), EXIT_OK)
        self.assertEqual(self.enables(), ("0", "0"))
        self.assertIs(registry.resolve("fan.boost").get(), True)
        self.assertEqual(helper.main(["set", "fan.boost", "off"]), EXIT_OK)
        self.assertEqual(self.enables(), ("2", "2"))
        self.assertEqual(helper.main(["set", "fan.boost", "custom"]), EXIT_INVALID)
        self.assertEqual(state.load()["settings"], {})

    def test_custom_speeds_and_mixed_modes_are_unknown(self):
        self.write(f"{ACER_HWMON}/pwm1_enable", "1")  # custom speed, set by another tool
        self.assertIsNone(registry.resolve("fan.boost").get())
        self.write(f"{ACER_HWMON}/pwm1_enable", "0")
        self.assertIsNone(registry.resolve("fan.boost").get())  # CPU fan Turbo, GPU fan automatic

    def test_one_fan(self):
        os.unlink(self.path(f"{ACER_HWMON}/pwm2_enable"))  # the firmware reports one fan only
        self.assertEqual(helper.main(["set", "fan.boost", "on"]), EXIT_OK)
        self.assertEqual(self.read(f"{ACER_HWMON}/pwm1_enable"), "0")

    def test_no_fan_control_no_setting(self):
        for name in ("pwm1_enable", "pwm2_enable"):
            os.unlink(self.path(f"{ACER_HWMON}/{name}"))
        self.assertIsNone(registry.resolve("fan.boost"))

    def test_manifest_allows_only_the_acer_device(self):
        from laptux.helper.main import _write

        feature = registry.resolve("fan.boost")
        self.write("/sys/class/hwmon/hwmon1/pwm1_enable", "2")  # coretemp, not acer
        feature._attrs = lambda: [self.path("/sys/class/hwmon/hwmon1/pwm1_enable")]
        with self.assertRaises(manifest.ManifestError):
            _write(feature, True)
        self.assertEqual(self.read("/sys/class/hwmon/hwmon1/pwm1_enable"), "2")

    def test_capture_keeps_what_the_backend_reads(self):
        files, _dirs, _links = report.collect()
        for name in ("name", "pwm1_enable", "pwm2_enable"):
            self.assertIn(f"{ACER_HWMON}/{name}", files)


class PredatorHelios16(FakeMachineTest):
    """Linuwu-Sense instead of acer-wmi; no standard battery health mode on this model."""

    profile = "predator-helios-16"

    def test_power_modes_with_acer_names(self):
        feature = registry.resolve("power.profile")
        self.assertIsInstance(feature, PlatformProfile)
        self.assertEqual([c.label for c in feature.choices()], ["Eco", "Quiet", "Balanced", "Performance", "Turbo"])
        self.assertEqual(helper.main(["set", "power.profile", "performance"]), EXIT_OK)
        self.assertEqual(self.read("/sys/firmware/acpi/platform_profile"), "performance")
        self.assertEqual(feature.describe_value("performance"), "Turbo")

    def test_sensors_without_fan_control(self):
        self.assertIn("Acer · CPU fan", [r.label for r in read_sensors()])
        self.assertFalse(os.path.exists(self.path("/sys/devices/platform/acer-wmi/hwmon/hwmon4/pwm1_enable")))

    def test_device_and_checks(self):
        dev = device_info()
        self.assertEqual((dev.vendor_id, dev.series, dev.display_name),
                         ("acer", "predator", "Acer Predator PH16-72"))
        self.assertFalse([c for c in doctor.run_checks() if "not loaded" in c.title])  # Linuwu-Sense replaces it

    def test_no_charging_mode_without_experimental_features(self):
        self.assertIsNone(registry.resolve("battery.charge_mode"))
        self.assertIsNone(registry.resolve("fan.boost"))


class Linuwu(FakeMachineTest):
    """The two Linuwu-Sense settings Laptux uses: experimental, never restored at boot."""

    profile = "predator-helios-16"

    def test_battery_limiter(self):
        feature = registry.resolve("battery.charge_mode", experimental=True)
        self.assertIsInstance(feature, BatteryLimiter)
        self.assertEqual((feature.tier, feature.persist), (EXPERIMENTAL, False))
        self.assertEqual([(c.value, c.label) for c in feature.choices()],
                         [("standard", "Standard"), ("conservation", "Limit to 80%")])
        self.assertEqual(feature.get(), "standard")
        self.assertEqual(helper.main(["set", "battery.charge_mode", "conservation"]), EXIT_UNSUPPORTED)  # switch off
        self.assertEqual(helper.main(["set", "--experimental", "battery.charge_mode", "conservation"]), EXIT_OK)
        self.assertEqual(self.read(f"{SENSE}/battery_limiter"), "1")
        self.assertEqual(helper.main(["set", "--experimental", "battery.charge_mode", "standard"]), EXIT_OK)
        self.assertEqual(self.read(f"{SENSE}/battery_limiter"), "0")
        self.assertEqual(helper.main(["set", "--experimental", "battery.charge_mode", "rapid"]), EXIT_INVALID)
        self.assertEqual(state.load()["settings"], {})

    def test_limiter_steps_aside_for_the_standard_interface(self):
        self.write("/sys/class/power_supply/BAT1/charge_types", "[Standard] Long_Life")  # acer-wmi-battery, 7.4
        self.assertIsInstance(registry.resolve("battery.charge_mode", experimental=True), ChargeTypes)

    def test_fan_speed(self):
        feature = registry.resolve("fan.boost", experimental=True)
        self.assertIsInstance(feature, FanSpeed)
        self.assertEqual((feature.tier, feature.persist, feature.get()), (EXPERIMENTAL, False, False))
        self.assertEqual(helper.main(["set", "--experimental", "fan.boost", "on"]), EXIT_OK)
        self.assertEqual(self.read(f"{SENSE}/fan_speed"), "100,100")
        self.assertIs(feature.get(), True)
        self.assertEqual(helper.main(["set", "--experimental", "fan.boost", "off"]), EXIT_OK)
        self.assertEqual(self.read(f"{SENSE}/fan_speed"), "0,0")
        self.write(f"{SENSE}/fan_speed", "50,70")  # custom speeds from another tool
        self.assertIsNone(feature.get())

    def test_nothing_without_the_module(self):
        shutil.rmtree(self.path("/sys/module/linuwu_sense"))
        self.assertIsNone(registry.resolve("battery.charge_mode", experimental=True))
        self.assertIsNone(registry.resolve("fan.boost", experimental=True))

    def test_nitro_sense_group(self):
        shutil.move(self.path(SENSE), self.path("/sys/devices/platform/acer-wmi/nitro_sense"))
        self.assertEqual(helper.main(["set", "--experimental", "fan.boost", "on"]), EXIT_OK)
        self.assertEqual(self.read("/sys/devices/platform/acer-wmi/nitro_sense/fan_speed"), "100,100")

    def test_manifest_allows_only_the_two_files(self):
        from laptux.helper.main import _write

        feature = registry.resolve("fan.boost", experimental=True)
        with mock.patch("laptux.vendors.acer.linuwu.attribute",
                        return_value=self.path(f"{SENSE}/battery_calibration")), self.assertRaises(manifest.ManifestError):
            _write(feature, True)
        self.assertEqual(self.read(f"{SENSE}/battery_calibration"), "0")

    def test_diagnostics_point_to_experimental_features(self):
        titles = [c.title for c in doctor.notices()]
        self.assertIn("More Acer settings are available", titles)
        registry.set_experimental(True)
        checks = {c.title: c for c in doctor.run_checks()}
        self.assertIn("Maximum fan speed", checks["Linuwu-Sense is in use"].detail)

    def test_capture(self):
        files, _dirs, _links = report.collect()
        for name in ("battery_limiter", "fan_speed"):
            self.assertIn(f"{SENSE}/{name}", files)
        self.assertNotIn(f"{SENSE}/battery_calibration", files)


if __name__ == "__main__":
    unittest.main()
