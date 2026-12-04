"""ASUS plugin (PK-V05): asusd and supergfxd over D-Bus when they run, the generic backends otherwise."""

import json
import shutil
import unittest

from laptux import helper
from laptux.backends.generic.battery import ChargeEndThreshold
from laptux.backends.generic.devices import KbdBacklightSysfs
from laptux.backends.generic.power import PlatformProfile
from laptux.backends.generic.sensors import read_sensors
from laptux.core import conflicts, doctor, plugins, privileged, registry, state
from laptux.core.commands import CommandError, DemoStore
from laptux.core.device import DeviceInfo, device_info
from laptux.core.model import END_THRESHOLD
from laptux.core.privileged import EXIT_INVALID, EXIT_OK
from laptux.vendors import asus
from laptux.vendors.asus import dbus
from laptux.vendors.asus.backends import AsusdChargeLimit, AsusdPowerProfile, SupergfxdMode
from tests.helpers import FakeMachineTest

ASUSD = "dbus:xyz.ljones.Asusd:"
SUPERGFXD = "dbus:org.supergfxctl.Daemon:"
SYSFS_LIMIT = "/sys/class/power_supply/BAT0/charge_control_end_threshold"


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


class Vivobook(FakeMachineTest):
    """No asusd and no supergfxd: the generic backends."""

    profile = "vivobook"

    def test_generic_backends(self):
        self.assertIsInstance(registry.resolve(END_THRESHOLD), ChargeEndThreshold)
        self.assertIsInstance(registry.resolve("power.profile"), PlatformProfile)
        self.assertIsInstance(registry.resolve("keyboard.backlight"), KbdBacklightSysfs)
        self.assertIsNone(registry.resolve("gpu.mode"))
        self.assertEqual(helper.main(["set", END_THRESHOLD, "80"]), EXIT_OK)
        self.assertEqual(self.read("/sys/class/power_supply/BAT0/charge_control_end_threshold"), "80")
        self.assertEqual(helper.main(["set", "power.profile", "quiet"]), EXIT_OK)
        self.assertEqual(self.read("/sys/firmware/acpi/platform_profile"), "quiet")

    def test_device_and_sensors(self):
        dev = device_info()
        self.assertEqual((dev.vendor_id, dev.series, dev.machine_type, dev.display_name),
                         ("asus", "vivobook", "X1502ZA", "ASUS Vivobook X1502ZA"))
        self.assertIn("ASUS · cpu_fan", [r.label for r in read_sensors()])
        self.assertFalse([c for c in doctor.run_checks() if "asus-wmi" in c.title])


class Busctl(unittest.TestCase):
    def test_parsing(self):
        self.assertEqual((dbus.number("y 80"), dbus.number("u 0"), dbus.number("s \"6.3.8\""), dbus.number(None)),
                         (80, 0, None, None))
        self.assertEqual(dbus.numbers("au 3 2 0 1"), [2, 0, 1])
        self.assertEqual((dbus.numbers("au 0"), dbus.numbers("au 2 0"), dbus.numbers("u 1")), ([], [], []))


class ThroughTheDaemons(FakeMachineTest):
    """asusd and supergfxd answer: Laptux changes the settings through them and never writes sysfs."""

    profile = "rog-zephyrus-g14"

    def test_charge_limit_through_asusd(self):
        feature = registry.resolve(END_THRESHOLD)
        self.assertIsInstance(feature, AsusdChargeLimit)
        self.assertEqual((feature.privileged, feature.persist, feature.via), (False, False, "asusd.service"))
        self.assertEqual((feature.get(), feature.bounds()), (80, (20, 100, 1)))
        privileged.apply_many([(feature, 60)])  # as the user, no helper
        self.assertEqual(DemoStore.get(ASUSD + "ChargeControlEndThreshold"), "y 60")
        self.assertEqual(self.read(SYSFS_LIMIT), "80")  # asusd writes it, not Laptux
        self.assertEqual(feature.get(), 60)
        with self.assertRaises(ValueError):
            feature.parse("10")  # asusd refuses limits below 20
        self.assertEqual(state.load()["settings"], {})

    def test_power_mode_through_asusd_before_power_profiles_daemon(self):
        feature = registry.resolve("power.profile")
        self.assertIsInstance(feature, AsusdPowerProfile)
        self.assertEqual([c.value for c in feature.choices()], ["quiet", "balanced", "performance"])
        self.assertEqual(feature.get(), "balanced")
        privileged.apply_local(feature, feature.parse("silent"))  # an alias of the lowest mode
        self.assertEqual(DemoStore.get(ASUSD + "PlatformProfile"), "u 2")
        self.assertEqual(feature.get(), "quiet")
        self.assertEqual(self.read("/sys/firmware/acpi/platform_profile"), "balanced")
        DemoStore.set(ASUSD + "PlatformProfile", "u 4")  # set by asusctl
        self.assertEqual(feature.describe_value(feature.get()), "Custom")

    def test_gpu_mode_through_supergfxd(self):
        feature = registry.resolve("gpu.mode")
        self.assertIsInstance(feature, SupergfxdMode)
        self.assertEqual([c.value for c in feature.choices()], ["hybrid", "integrated"])
        self.assertEqual(feature.get(), "hybrid")
        privileged.apply_local(feature, feature.parse("integrated"))
        self.assertEqual(feature.get(), "integrated")
        self.assertEqual(feature.warning("integrated"), "Log out and back in to finish switching the GPU mode.")
        DemoStore.set(SUPERGFXD + "SetMode", "u 4")
        privileged.apply_local(feature, "hybrid")
        self.assertEqual(feature.warning("hybrid"), "")

    def test_the_helper_refuses_them(self):
        self.assertEqual(helper.main(["set", END_THRESHOLD, "60"]), EXIT_INVALID)  # not a root setting here
        self.assertEqual(self.read(SYSFS_LIMIT), "80")

    def test_diagnostics_point_to_asusctl(self):
        checks = {c.title: c for c in doctor.run_checks()}
        self.assertIn("AniMe", checks["Some ASUS settings stay with asusctl"].detail)
        self.assertNotIn("Some ASUS settings stay with asusctl", [c.title for c in doctor.notices()])

    def test_no_conflict_when_laptux_goes_through_them(self):
        titles = {c.title for c in conflicts.find({f.id: f for f in registry.detect()})}
        self.assertNotIn("asusd also manages this laptop", titles)
        self.assertNotIn("supergfxd also switches the GPU mode", titles)
        self.assertFalse([c for c in doctor.run_checks() if "cannot reach" in c.title])


class DaemonsThatDoNotAnswer(FakeMachineTest):
    """asusd and supergfxd run (or start at boot) but Laptux cannot reach them: hands off their files."""

    profile = "rog-zephyrus-g14"

    def setUp(self):
        super().setUp()
        data = {k: v for k, v in DemoStore.load().items() if not k.startswith("dbus:")}
        self.write("/demo/state.json", json.dumps(data))
        DemoStore.set("gpu.mode", "on-demand")  # prime-select would take the GPU mode
        DemoStore.set("gpu.mode:choices", "on-demand nvidia intel")

    def test_settings_stay_with_the_daemons(self):
        limit, profile, gpu = (registry.resolve(fid) for fid in (END_THRESHOLD, "power.profile", "gpu.mode"))
        self.assertIsInstance(limit, AsusdChargeLimit)
        self.assertIsInstance(profile, AsusdPowerProfile)
        self.assertIsInstance(gpu, SupergfxdMode)
        self.assertEqual((limit.get(), profile.get(), gpu.get()), (None, None, None))
        for feature, value in ((limit, 60), (profile, "quiet"), (gpu, "integrated")):
            with self.subTest(feature.id), self.assertRaises(CommandError) as raised:
                privileged.apply_local(feature, value)
            self.assertIn("cannot reach", str(raised.exception))
        self.assertEqual(self.read(SYSFS_LIMIT), "80")
        self.assertEqual(self.read("/sys/firmware/acpi/platform_profile"), "balanced")

    def test_also_when_only_enabled(self):
        DemoStore.set("service:asusd.service", "inactive")  # at boot, before asusd starts
        DemoStore.set("enabled:asusd.service", "enabled")
        self.assertIsInstance(registry.resolve(END_THRESHOLD), AsusdChargeLimit)
        state.remember(END_THRESHOLD, "60")
        self.assertEqual(helper.main(["restore"]), EXIT_OK)
        self.assertEqual(self.read(SYSFS_LIMIT), "80")

    def test_generic_backends_once_asusd_is_gone(self):
        DemoStore.set("service:asusd.service", "inactive")
        self.assertIsInstance(registry.resolve(END_THRESHOLD), ChargeEndThreshold)
        self.assertNotIsInstance(registry.resolve("power.profile"), AsusdPowerProfile)

    def test_diagnostics_explain_it(self):
        titles = {c.title: c for c in doctor.notices()}
        self.assertIn("asusctl 6.1", titles["Laptux cannot reach asusd"].detail)
        self.assertIn("Laptux cannot reach supergfxd", titles)


class RogZephyrusG14(FakeMachineTest):
    profile = "rog-zephyrus-g14"

    def test_device(self):
        dev = device_info()
        self.assertEqual((dev.vendor_id, dev.series, dev.machine_type, dev.display_name),
                         ("asus", "rog", "GA403UV", "ASUS ROG Zephyrus G14 GA403UV"))

    def test_without_asusctl(self):
        DemoStore.set("service:asusd.service", "inactive")
        data = {k: v for k, v in DemoStore.load().items() if not k.startswith("dbus:xyz")}
        self.write("/demo/state.json", json.dumps(data))
        self.assertIn("asusctl offers more ASUS settings", [c.title for c in doctor.run_checks()])

    def test_missing_driver_shows_on_the_dashboard(self):
        shutil.rmtree(self.path("/sys/module/asus_wmi"))
        notices = [c for c in doctor.notices() if c.title == "The asus-wmi driver is not loaded"]
        self.assertEqual(len(notices), 1)
        self.assertTrue(notices[0].url.endswith("vendors/asus.md"))


if __name__ == "__main__":
    unittest.main()
