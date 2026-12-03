import unittest

from laptux import features
from laptux.backends.generic.power_supply import ac_online, batteries
from laptux.core import sysfs
from laptux.core.device import device_info
from laptux.features.battery import ChargeTypes, IdeapadConservationLegacy
from tests.helpers import FakeMachineTest

BAT = "/sys/class/power_supply/BAT0/"


class IdeapadGaming3(FakeMachineTest):
    profile = "ideapad-gaming-3"

    def test_device_detection(self):
        info = device_info()
        self.assertEqual(info.model, "IdeaPad Gaming 3 15ACH6")
        self.assertEqual(info.machine_type, "82K2")
        self.assertEqual(info.series, "ideapad")
        self.assertEqual(info.display_name, "Lenovo IdeaPad Gaming 3 15ACH6")

    def test_charge_types_preferred_over_legacy(self):
        feature = features.resolve("battery.charge_mode")
        self.assertIsInstance(feature, ChargeTypes)
        self.assertEqual([c.value for c in feature.choices()], ["standard", "conservation", "rapid"])
        self.assertEqual(feature.get(), "conservation")

    def test_switch_to_rapid_and_back(self):
        feature = features.resolve("battery.charge_mode")
        feature.set(feature.parse("rapid"))
        self.assertEqual(self.read(BAT + "charge_types"), "[Fast] Standard Long_Life")
        feature.set(feature.parse("standard"))
        self.assertEqual(feature.get(), "standard")

    def test_aliases(self):
        feature = features.resolve("battery.charge_mode")
        self.assertEqual(feature.parse("Long_Life"), "conservation")
        self.assertEqual(feature.parse("fast"), "rapid")
        self.assertEqual(feature.parse("CONSERVATION"), "conservation")
        with self.assertRaises(ValueError):
            feature.parse("turbo")

    def test_rejected_value_raises(self):
        with self.assertRaises(sysfs.SysfsError):
            sysfs.write(self.path(BAT + "charge_types"), "Bypass")

    def test_battery_health(self):
        (bat,) = batteries()
        self.assertEqual(bat.capacity, 60)
        self.assertAlmostEqual(bat.health_percent, 41.2 / 45.0 * 100, places=3)
        self.assertEqual(bat.health_rating, "good")
        self.assertEqual(bat.cycle_count, 142)
        self.assertTrue(ac_online())

    def test_toggles(self):
        fn_lock = features.resolve("input.fn_lock")
        self.assertFalse(fn_lock.get())
        fn_lock.set(fn_lock.parse("on"))
        self.assertTrue(fn_lock.get())
        self.assertEqual(self.read("/sys/bus/platform/devices/VPC2004:00/fn_lock"), "1")
        with self.assertRaises(ValueError):
            fn_lock.parse("maybe")

    def test_keyboard_backlight_levels(self):
        kbd = features.resolve("input.kbd_backlight")
        self.assertEqual([c.label for c in kbd.choices()], ["Off", "Low", "High"])
        kbd.set(kbd.parse("high"))
        self.assertEqual(kbd.get(), "2")
        with self.assertRaises(sysfs.SysfsError):
            sysfs.write(self.path("/sys/class/leds/platform::kbd_backlight/brightness"), "5")

    def test_command_features_use_demo_store(self):
        profile = features.resolve("power.profile")
        self.assertFalse(profile.privileged)
        self.assertEqual(profile.parse("quiet"), "power-saver")
        profile.set("performance")
        self.assertEqual(profile.get(), "performance")
        gpu = features.resolve("gpu.mode")
        self.assertTrue(gpu.needs_reboot)
        self.assertEqual(gpu.parse("hybrid"), "on-demand")

    def test_detect_lists_expected_features(self):
        ids = [f.id for f in features.detect()]
        for fid in ("battery.charge_mode", "power.profile", "gpu.mode", "input.fn_lock",
                    "input.kbd_backlight", "device.usb_charging"):
            self.assertIn(fid, ids)
        self.assertNotIn("battery.thresholds", ids)
        self.assertNotIn("device.fan_mode", ids)


class IdeapadLegacy(FakeMachineTest):
    profile = "ideapad-legacy"

    def test_legacy_conservation(self):
        feature = features.resolve("battery.charge_mode")
        self.assertIsInstance(feature, IdeapadConservationLegacy)
        self.assertEqual([c.value for c in feature.choices()], ["standard", "conservation"])
        feature.set(feature.parse("on"))
        self.assertEqual(self.read("/sys/bus/platform/devices/VPC2004:00/conservation_mode"), "1")
        with self.assertRaises(ValueError):
            feature.parse("rapid")

    def test_platform_profile_and_fan_mode(self):
        profile = features.resolve("power.profile")
        self.assertTrue(profile.privileged)
        self.assertEqual(profile.parse("quiet"), "low-power")
        profile.set("performance")
        self.assertEqual(self.read("/sys/firmware/acpi/platform_profile"), "performance")
        fan = features.resolve("device.fan_mode")
        self.write("/sys/bus/platform/devices/VPC2004:00/fan_mode", "133")
        self.assertEqual(fan.get(), "0")
        self.assertEqual(fan.parse("dust"), "2")

    def test_charging_time_estimate(self):
        (bat,) = batteries()
        self.assertTrue(bat.is_charging)
        self.assertAlmostEqual(bat.hours_remaining, (55.1 - 27.3) / 24.6, places=3)


class ThinkPad(FakeMachineTest):
    profile = "thinkpad-t14"

    def test_thresholds(self):
        feature = features.resolve("battery.thresholds")
        self.assertEqual(feature.get(), (75, 80))
        self.assertEqual(feature.parse("40-60"), (40, 60))
        self.assertEqual(feature.parse("90"), (75, 90))  # keeps the current start
        with self.assertRaises(ValueError):
            feature.parse("80-70")
        with self.assertRaises(ValueError):
            feature.parse("101")

    def test_threshold_write_order(self):
        feature = features.resolve("battery.thresholds")
        feature.set((85, 95))  # new start above current end: end must be written first
        self.assertEqual(feature.get(), (85, 95))
        feature.set((40, 50))  # new end below current start: start first
        self.assertEqual(feature.get(), (40, 50))

    def test_charge_behaviour(self):
        feature = features.resolve("battery.charge_behaviour")
        self.assertFalse(feature.persist)
        feature.set(feature.parse("inhibit-charge"))
        self.assertEqual(self.read(BAT + "charge_behaviour"), "auto [inhibit-charge] force-discharge")

    def test_no_ideapad_features(self):
        ids = [f.id for f in features.detect()]
        self.assertNotIn("battery.charge_mode", ids)
        self.assertNotIn("input.fn_lock", ids)


class Generic(FakeMachineTest):
    profile = "generic"

    def test_end_only_threshold(self):
        info = device_info()
        self.assertFalse(info.is_lenovo)
        feature = features.resolve("battery.thresholds")
        self.assertFalse(feature.has_start())
        self.assertEqual(feature.parse("60"), (None, 60))
        self.assertEqual(feature.parse("50-60"), (None, 60))
        feature.set((None, 60))
        self.assertEqual(self.read(BAT + "charge_control_end_threshold"), "60")

    def test_zero_cycle_count_is_unknown(self):
        (bat,) = batteries()
        self.assertIsNone(bat.cycle_count)


class PeripheralBatteries(FakeMachineTest):
    def test_mouse_battery_is_ignored(self):
        self.write("/sys/class/power_supply/hidpp_battery_0/type", "Battery")
        self.write("/sys/class/power_supply/hidpp_battery_0/scope", "Device")
        self.assertEqual([b.name for b in batteries()], ["BAT0"])


class VanishedAttributes(FakeMachineTest):
    """A feature whose driver went away fails cleanly instead of crashing."""

    profile = "generic"

    def test_write_without_attribute_is_a_sysfs_error(self):
        self.assertFalse(sysfs.exists(None))
        with self.assertRaises(sysfs.SysfsError):
            sysfs.write(None, "1")

    def test_keyboard_backlight_without_led(self):
        feature = features.KbdBacklightSysfs()
        self.assertFalse(feature.available())
        self.assertIsNone(feature.get())
        with self.assertRaises(sysfs.SysfsError):
            feature.set("1")


if __name__ == "__main__":
    unittest.main()
