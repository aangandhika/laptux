import shutil
import unittest

from laptux import helper
from laptux.backends.generic.battery import ChargeTypes, parse_thresholds
from laptux.backends.generic.devices import GnomeTouchpad, KbdBacklightSysfs
from laptux.backends.generic.power_supply import ac_online, batteries, battery_name
from laptux.core import privileged, registry, sysfs
from laptux.core.device import device_info
from laptux.core.model import END_THRESHOLD, START_THRESHOLD
from laptux.core.privileged import EXIT_INVALID
from laptux.vendors.lenovo.ideapad import IdeapadConservationLegacy, TouchpadEC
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
        feature = registry.resolve("battery.charge_mode")
        self.assertIsInstance(feature, ChargeTypes)
        self.assertEqual([c.value for c in feature.choices()], ["standard", "conservation", "rapid"])
        self.assertEqual(feature.get(), "conservation")

    def test_switch_to_rapid_and_back(self):
        feature = registry.resolve("battery.charge_mode")
        feature.set(feature.parse("rapid"))
        self.assertEqual(self.read(BAT + "charge_types"), "[Fast] Standard Long_Life")
        feature.set(feature.parse("standard"))
        self.assertEqual(feature.get(), "standard")

    def test_aliases(self):
        feature = registry.resolve("battery.charge_mode")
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
        fn_lock = registry.resolve("keyboard.fn_lock")
        self.assertFalse(fn_lock.get())
        fn_lock.set(fn_lock.parse("on"))
        self.assertTrue(fn_lock.get())
        self.assertEqual(self.read("/sys/bus/platform/devices/VPC2004:00/fn_lock"), "1")
        with self.assertRaises(ValueError):
            fn_lock.parse("maybe")

    def test_keyboard_backlight_levels(self):
        kbd = registry.resolve("keyboard.backlight")
        self.assertEqual([c.label for c in kbd.choices()], ["Off", "Low", "High"])
        kbd.set(kbd.parse("high"))
        self.assertEqual(kbd.get(), "2")
        with self.assertRaises(sysfs.SysfsError):
            sysfs.write(self.path("/sys/class/leds/platform::kbd_backlight/brightness"), "5")

    def test_command_features_use_demo_store(self):
        profile = registry.resolve("power.profile")
        self.assertFalse(profile.privileged)
        self.assertEqual(profile.parse("quiet"), "power-saver")
        profile.set("performance")
        self.assertEqual(profile.get(), "performance")
        gpu = registry.resolve("gpu.mode")
        self.assertTrue(gpu.needs_reboot)
        self.assertEqual(gpu.parse("hybrid"), "on-demand")

    def test_detect_lists_expected_features(self):
        ids = [f.id for f in registry.detect()]
        for fid in ("battery.charge_mode", "power.profile", "gpu.mode", "keyboard.fn_lock",
                    "keyboard.backlight", "usb.always_on"):
            self.assertIn(fid, ids)
        self.assertNotIn(END_THRESHOLD, ids)
        self.assertNotIn("fan.mode", ids)


class IdeapadLegacy(FakeMachineTest):
    profile = "ideapad-legacy"

    def test_legacy_conservation(self):
        feature = registry.resolve("battery.charge_mode")
        self.assertIsInstance(feature, IdeapadConservationLegacy)
        self.assertEqual([c.value for c in feature.choices()], ["standard", "conservation"])
        feature.set(feature.parse("on"))
        self.assertEqual(self.read("/sys/bus/platform/devices/VPC2004:00/conservation_mode"), "1")
        with self.assertRaises(ValueError):
            feature.parse("rapid")

    def test_platform_profile_and_fan_mode(self):
        profile = registry.resolve("power.profile")
        self.assertTrue(profile.privileged)
        self.assertEqual(profile.parse("quiet"), "low-power")
        profile.set("performance")
        self.assertEqual(self.read("/sys/firmware/acpi/platform_profile"), "performance")
        fan = registry.resolve("fan.mode")
        self.write("/sys/bus/platform/devices/VPC2004:00/fan_mode", "133")
        self.assertEqual(fan.get(), "0")
        self.assertEqual(fan.parse("dust"), "2")

    def test_charging_time_estimate(self):
        (bat,) = batteries()
        self.assertTrue(bat.is_charging)
        self.assertAlmostEqual(bat.hours_remaining, (55.1 - 27.3) / 24.6, places=3)


class ThinkPad(FakeMachineTest):
    profile = "thinkpad-t14"

    def test_thresholds_are_two_features(self):
        start, end = registry.resolve(START_THRESHOLD), registry.resolve(END_THRESHOLD)
        self.assertEqual((start.get(), end.get()), (75, 80))
        self.assertEqual(parse_thresholds("40-60", True, 75), {START_THRESHOLD: 40, END_THRESHOLD: 60})
        self.assertEqual(parse_thresholds("90", True, 75), {START_THRESHOLD: 75, END_THRESHOLD: 90})  # keeps start
        self.assertEqual(parse_thresholds("60", True, 75), {START_THRESHOLD: 59, END_THRESHOLD: 60})
        with self.assertRaises(ValueError):
            parse_thresholds("80-70", True, 75)
        with self.assertRaises(ValueError):
            parse_thresholds("101", True, 75)
        with self.assertRaises(ValueError):
            end.parse("101")

    def test_threshold_write_order(self):
        start, end = registry.resolve(START_THRESHOLD), registry.resolve(END_THRESHOLD)
        # New start above the current end: the end must be written first.
        privileged.apply_many([(start, 85), (end, 95)])
        self.assertEqual((start.get(), end.get()), (85, 95))
        # New end below the current start: the start goes first.
        privileged.apply_many([(end, 50), (start, 40)])
        self.assertEqual((start.get(), end.get()), (40, 50))
        with self.assertRaises(privileged.PrivilegedError):
            privileged.apply_many([(start, 60), (end, 60)])
        with self.assertRaises(privileged.PrivilegedError):
            privileged.apply_many([(start, 55)])  # above the current end of 50

    def test_charge_behaviour(self):
        feature = registry.resolve("battery.charge_behaviour")
        self.assertFalse(feature.persist)
        feature.set(feature.parse("inhibit-charge"))
        self.assertEqual(self.read(BAT + "charge_behaviour"), "auto [inhibit-charge] force-discharge")

    def test_no_ideapad_features(self):
        ids = [f.id for f in registry.detect()]
        self.assertNotIn("battery.charge_mode", ids)
        self.assertNotIn("keyboard.fn_lock", ids)


class Legion(FakeMachineTest):
    profile = "legion-5"

    def test_custom_profile_is_a_state_not_a_choice(self):
        # Gamezone lists "custom" in platform_profile_choices, but the kernel refuses to write it
        # there (drivers/acpi/platform_profile.c): it is only ever reported.
        feature = registry.resolve("power.profile")
        self.assertEqual([c.value for c in feature.choices()], ["low-power", "balanced", "performance", "max-power"])
        with self.assertRaises(ValueError):
            feature.parse("custom")
        self.assertEqual(helper.main(["set", "power.profile", "custom"]), EXIT_INVALID)
        self.write("/sys/firmware/acpi/platform_profile", "custom")
        self.assertEqual(feature.get(), "custom")
        self.assertEqual(feature.describe_value("custom"), "Custom")
        self.assertEqual(feature.describe_value("balanced"), "Balanced")

    def test_low_power_and_quiet_get_different_names(self):
        feature = registry.resolve("power.profile")
        self.assertEqual(feature.describe_value("low-power"), "Quiet")  # the lowest mode, when alone
        self.write("/sys/firmware/acpi/platform_profile_choices", "low-power quiet balanced performance")
        labels = [c.label for c in feature.choices()]
        self.assertEqual(labels, ["Low power", "Quiet", "Balanced", "Performance"])
        self.assertEqual(feature.describe_value("low-power"), "Low power")


class Generic(FakeMachineTest):
    profile = "generic-only"

    def test_end_only_threshold(self):
        info = device_info()
        self.assertEqual(info.vendor_id, "")
        self.assertIsNone(registry.resolve(START_THRESHOLD))
        self.assertEqual(parse_thresholds("60", False, None), {END_THRESHOLD: 60})
        self.assertEqual(parse_thresholds("50-60", False, None), {END_THRESHOLD: 60})
        privileged.apply_many([(registry.resolve(END_THRESHOLD), 60)])
        self.assertEqual(self.read(BAT + "charge_control_end_threshold"), "60")

    def test_standard_interfaces_without_a_vendor_plugin(self):
        # SPEC.md §21: power mode, stop threshold and keyboard backlight work on any brand.
        from laptux.core import plugins

        self.assertEqual(plugins.matching(device_info().vendor), [])
        found = {f.id: f for f in registry.detect()}
        self.assertEqual(found["power.profile"].backend, "ACPI platform_profile")
        self.assertIn(END_THRESHOLD, found)
        self.assertEqual(found["keyboard.backlight"].backend, "LED class: *::kbd_backlight")
        self.assertNotIn("battery.charge_mode", found)

    def test_zero_cycle_count_is_unknown(self):
        (bat,) = batteries()
        self.assertIsNone(bat.cycle_count)


class BatteryNames(FakeMachineTest):
    profile = "ideapad-gaming-3-real"

    def test_names_handed_over_as_hex_bytes(self):
        # Recorded on the laptop: manufacturer "0x53 0x4D 0x50 0x00 0x32 0x30 ...", model "0x4C 0x32 0x30 ...".
        (bat,) = batteries()
        self.assertEqual((bat.manufacturer, bat.model), ("SMP", "L20M3PC2"))

    def test_other_names_stay_as_they_are(self):
        self.assertEqual(battery_name("LGC"), "LGC")
        self.assertEqual(battery_name("5B10W51826 0x41"), "5B10W51826 0x41")
        self.assertEqual(battery_name("0x00 0x00"), "")
        self.assertEqual(battery_name("0x41 0x0A 0x42"), "AB")


class PeripheralBatteries(FakeMachineTest):
    def test_mouse_battery_is_ignored(self):
        self.write("/sys/class/power_supply/hidpp_battery_0/type", "Battery")
        self.write("/sys/class/power_supply/hidpp_battery_0/scope", "Device")
        self.assertEqual([b.name for b in batteries()], ["BAT0"])


class VanishedAttributes(FakeMachineTest):
    """A feature whose driver went away fails cleanly instead of crashing."""

    profile = "generic-only"

    def test_write_without_attribute_is_a_sysfs_error(self):
        self.assertFalse(sysfs.exists(None))
        with self.assertRaises(sysfs.SysfsError):
            sysfs.write(None, "1")

    def test_keyboard_backlight_without_led(self):
        shutil.rmtree(self.path("/sys/class/leds"))
        feature = KbdBacklightSysfs()
        self.assertFalse(feature.available())
        self.assertIsNone(feature.get())
        with self.assertRaises(sysfs.SysfsError):
            feature.set("1")


class TakesAwayPointer(unittest.TestCase):
    """SPEC.md §11.5: values that may leave a laptop without a pointer get the "Keep this change?" countdown."""

    def test_touchpad_off_through_gnome(self):
        feature = GnomeTouchpad()
        self.assertTrue(feature.takes_away_pointer("disabled"))
        self.assertFalse(feature.takes_away_pointer("enabled"))
        self.assertFalse(feature.takes_away_pointer("disabled-on-external-mouse"))  # a mouse is there

    def test_touchpad_off_in_the_embedded_controller(self):
        feature = TouchpadEC()
        self.assertTrue(feature.takes_away_pointer(False))
        self.assertFalse(feature.takes_away_pointer(True))

    def test_other_settings_never_ask(self):
        self.assertFalse(KbdBacklightSysfs().takes_away_pointer("0"))
        self.assertFalse(IdeapadConservationLegacy().takes_away_pointer("standard"))


if __name__ == "__main__":
    unittest.main()
