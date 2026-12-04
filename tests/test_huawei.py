"""Huawei and HONOR plugin (PK-V07): MateBook and MagicBook laptops through the huawei-wmi driver."""

import os
import shutil
import tarfile
import tempfile
import unittest

from laptux import helper
from laptux.backends.generic.battery import ChargeEndThreshold, ChargeStartThreshold
from laptux.core import doctor, manifest, plugins, registry, report, state
from laptux.core.device import DeviceInfo, device_info
from laptux.core.model import END_THRESHOLD, START_THRESHOLD
from laptux.core.privileged import EXIT_INVALID, EXIT_OK
from laptux.vendors import huawei
from laptux.vendors.huawei.backends import HuaweiFnLock
from tests.helpers import FakeMachineTest

BAT = "/sys/class/power_supply/BAT0"
FN_LOCK = "/sys/devices/platform/huawei-wmi/fn_lock_state"


class Vendor(unittest.TestCase):
    def test_matches_both_brands(self):
        for name in ("HUAWEI", "HONOR", "Huawei"):
            self.assertTrue(huawei.VENDOR.matches(name), name)
        self.assertFalse(huawei.VENDOR.matches("LENOVO"))
        self.assertIn("huawei", [p.VENDOR.id for p in plugins.vendor_plugins()])

    def test_naming(self):
        cases = [
            (DeviceInfo(vendor="HUAWEI", product_name="HUAWEI MateBook X"), ("HUAWEI MateBook X", "", "matebook")),
            (DeviceInfo(vendor="HUAWEI", product_name="FLMH-XX", product_family="MateBook 14"),
             ("Huawei MateBook 14", "FLMH-XX", "matebook")),
            (DeviceInfo(vendor="HONOR", product_name="GOH-X", product_family="HONOR MagicBook"),
             ("HONOR MagicBook", "GOH-X", "magicbook")),
            (DeviceInfo(vendor="HUAWEI", product_name="MACH-WX9"), ("Huawei MACH-WX9", "", "huawei")),
        ]
        for info, (display, machine_type, series) in cases:
            self.assertEqual((info.display_name, info.machine_type, info.series), (display, machine_type, series))


class MateBook14(FakeMachineTest):
    profile = "matebook-14"

    def test_thresholds_through_the_generic_backends(self):
        self.assertIsInstance(registry.resolve(START_THRESHOLD), ChargeStartThreshold)
        self.assertIsInstance(registry.resolve(END_THRESHOLD), ChargeEndThreshold)
        self.assertEqual((registry.resolve(START_THRESHOLD).get(), registry.resolve(END_THRESHOLD).get()), (40, 70))

    def test_helper_writes_both_thresholds_in_a_safe_order(self):
        # The driver keeps the other value on each write; Laptux orders the writes so start < stop holds.
        self.assertEqual(helper.main(["set", START_THRESHOLD, "75", END_THRESHOLD, "90"]), EXIT_OK)
        self.assertEqual((self.read(f"{BAT}/charge_control_start_threshold"),
                          self.read(f"{BAT}/charge_control_end_threshold")), ("75", "90"))
        self.assertEqual(helper.main(["set", START_THRESHOLD, "0", END_THRESHOLD, "100"]), EXIT_OK)  # off
        self.assertEqual(helper.main(["set", START_THRESHOLD, "95", END_THRESHOLD, "90"]), EXIT_INVALID)

    def test_device_and_checks(self):
        dev = device_info()
        self.assertEqual(dev.vendor_id, "huawei")
        self.assertEqual(dev.display_name, "Huawei MateBook 14")
        titles = {c.title for c in doctor.run_checks()}
        self.assertFalse([t for t in titles if "huawei-wmi" in t or "Fn Lock" in t])

    def test_missing_driver_shows_on_the_dashboard(self):
        shutil.rmtree(self.path("/sys/module/huawei_wmi"))
        notice = next(c for c in doctor.notices() if "huawei-wmi" in c.title)
        self.assertEqual(notice.level, doctor.WARN)
        self.assertTrue(notice.url.endswith("docs/vendors/huawei.md"))

    def test_firmware_without_thresholds(self):
        for name in ("charge_control_start_threshold", "charge_control_end_threshold"):
            os.unlink(self.path(f"{BAT}/{name}"))
        self.assertIn("This model does not offer charge thresholds to Linux", {c.title for c in doctor.run_checks()})


class FnLock(FakeMachineTest):
    profile = "matebook-14"

    def test_read_and_write(self):
        feature = registry.resolve("keyboard.fn_lock")
        self.assertIsInstance(feature, HuaweiFnLock)
        self.assertIs(feature.get(), False)
        self.assertEqual(helper.main(["set", "keyboard.fn_lock", "on"]), EXIT_OK)
        self.assertEqual(self.read(FN_LOCK), "1")
        self.assertEqual(state.load()["settings"], {})
        self.assertEqual(helper.main(["set", "keyboard.fn_lock", "2"]), EXIT_INVALID)

    def test_undefined_state_hides_it(self):
        self.write(FN_LOCK, "-1")  # the firmware reports no state
        self.assertIsNone(registry.resolve("keyboard.fn_lock"))

    def test_manifest_guards_every_write(self):
        from laptux.helper.main import _write

        feature = registry.resolve("keyboard.fn_lock")
        feature.attr = lambda: self.path("/sys/devices/platform/huawei-wmi/charge_control_thresholds")
        with self.assertRaises(manifest.ManifestError):
            _write(feature, True)

    def test_capture_keeps_the_driver_files(self):
        out = tempfile.mkdtemp(prefix="laptux-capture-")
        try:
            with tarfile.open(report.capture(out)) as archive:
                tree = next(archive.extractfile(m).read().decode() for m in archive.getmembers()
                            if m.name.endswith("tree.toml"))
        finally:
            shutil.rmtree(out, ignore_errors=True)
        self.assertIn(FN_LOCK, tree)
        self.assertIn("/sys/devices/platform/huawei-wmi/charge_control_thresholds", tree)


class MagicBookX16(FakeMachineTest):
    profile = "magicbook-x16"

    def test_honor_naming(self):
        dev = device_info()
        self.assertEqual(dev.vendor_id, "huawei")
        self.assertEqual(dev.display_name, "HONOR MagicBook")
        self.assertEqual(dev.machine_type, "GOH-X")

    def test_fn_lock_hint_on_older_kernels(self):
        self.assertIsNone(registry.resolve("keyboard.fn_lock"))
        check = next(c for c in doctor.notices() if c.title.startswith("Fn Lock on newer models"))
        self.assertTrue(check.url.endswith("docs/vendors/huawei.md"))
        self.write("/proc/sys/kernel/osrelease", "7.3.1-arch1-1")
        self.assertFalse([c for c in doctor.notices() if c.title.startswith("Fn Lock on newer models")])


if __name__ == "__main__":
    unittest.main()
