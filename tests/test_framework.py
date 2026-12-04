"""Framework plugin (PK-V08): Framework laptops with their ChromeOS-style embedded controller."""

import shutil
import tarfile
import tempfile
import unittest

from laptux import helper
from laptux.backends.generic.battery import ChargeBehaviour, ChargeEndThreshold, ChargeStartThreshold
from laptux.backends.generic.devices import KbdBacklightSysfs
from laptux.backends.generic.sensors import read_sensors
from laptux.core import doctor, plugins, registry, report
from laptux.core.device import DeviceInfo, device_info
from laptux.core.model import END_THRESHOLD, START_THRESHOLD
from laptux.core.privileged import EXIT_INVALID, EXIT_OK
from laptux.vendors import framework
from laptux.vendors.framework.support import ec_firmware
from tests.helpers import FakeMachineTest

BAT = "/sys/class/power_supply/BAT1"
FIRMWARE_NOTE = "The charge limit is kept by the Framework firmware"


class Vendor(unittest.TestCase):
    def test_matches_framework_only(self):
        self.assertTrue(framework.VENDOR.matches("Framework"))
        self.assertFalse(framework.VENDOR.matches("LENOVO"))
        self.assertIn("framework", [p.VENDOR.id for p in plugins.vendor_plugins()])

    def test_naming(self):
        cases = [
            ("Laptop", "Framework Laptop", "framework"),
            ("Laptop (12th Gen Intel Core)", "Framework Laptop (12th Gen Intel Core)", "laptop13"),
            ("Laptop 13 (AMD Ryzen 7040Series)", "Framework Laptop 13 (AMD Ryzen 7040Series)", "laptop13"),
            ("Laptop 16 (AMD Ryzen 7040 Series)", "Framework Laptop 16 (AMD Ryzen 7040 Series)", "laptop16"),
            ("Laptop 12 (13th Gen Intel Core)", "Framework Laptop 12 (13th Gen Intel Core)", "laptop12"),
        ]
        for name, display, series in cases:
            info = DeviceInfo(vendor="Framework", product_name=name, product_family="Laptop")
            self.assertEqual((info.display_name, info.series, info.machine_type), (display, series, ""), name)


class Laptop13Amd(FakeMachineTest):
    """An EC with the standard charge control (cros_charge_control loaded)."""

    profile = "laptop-13-amd"

    def test_everything_through_the_generic_backends(self):
        found = {f.id: f for f in registry.detect(experimental=True)}
        self.assertIsInstance(found[START_THRESHOLD], ChargeStartThreshold)
        self.assertIsInstance(found[END_THRESHOLD], ChargeEndThreshold)
        self.assertIsInstance(found["battery.charge_behaviour"], ChargeBehaviour)
        self.assertIsInstance(found["keyboard.backlight"], KbdBacklightSysfs)
        self.assertEqual([c.value for c in found["battery.charge_behaviour"].choices()],
                         ["auto", "inhibit-charge", "force-discharge"])

    def test_helper_writes(self):
        self.assertEqual(helper.main(["set", START_THRESHOLD, "55", END_THRESHOLD, "60"]), EXIT_OK)
        self.assertEqual((self.read(f"{BAT}/charge_control_start_threshold"),
                          self.read(f"{BAT}/charge_control_end_threshold")), ("55", "60"))
        self.assertEqual(helper.main(["set", "battery.charge_behaviour", "inhibit-charge"]), EXIT_OK)
        self.assertIn("[inhibit-charge]", self.read(f"{BAT}/charge_behaviour"))
        self.assertEqual(helper.main(["set", START_THRESHOLD, "90", END_THRESHOLD, "80"]), EXIT_INVALID)

    def test_sensors_from_the_ec(self):
        labels = [r.label for r in read_sensors()]
        self.assertIn("EC · cpu_f75303@4d", labels)
        self.assertIn("EC · fan 1", labels)

    def test_device_and_checks(self):
        self.assertEqual(device_info().display_name, "Framework Laptop 13 (AMD Ryzen 7040Series)")
        titles = {c.title for c in doctor.run_checks()}
        self.assertIn("EC firmware azalea_v3.4.0", titles)
        self.assertNotIn(FIRMWARE_NOTE, titles)

    def test_missing_ec_driver_shows_on_the_dashboard(self):
        shutil.rmtree(self.path("/sys/module/cros_ec_lpcs"))
        notice = next(c for c in doctor.notices() if "cros_ec_lpcs" in c.title)
        self.assertEqual(notice.level, doctor.WARN)
        self.assertTrue(notice.url.endswith("docs/vendors/framework.md"))

    def test_ec_firmware_follows_the_running_copy(self):
        self.write("/sys/class/chromeos/cros_ec/version",
                   "RO version:    azalea_v3.4.0\nRW version:    azalea_v3.4.1\nFirmware copy: RO\n")
        self.assertEqual(ec_firmware(), "azalea_v3.4.0")
        self.write("/sys/class/chromeos/cros_ec/version", "RW version:    azalea_v3.4.1\n")
        self.assertEqual(ec_firmware(), "azalea_v3.4.1")

    def test_capture_keeps_the_ec_version(self):
        out = tempfile.mkdtemp(prefix="laptux-capture-")
        try:
            with tarfile.open(report.capture(out)) as archive:
                tree = next(archive.extractfile(m).read().decode() for m in archive.getmembers()
                            if m.name.endswith("tree.toml"))
        finally:
            shutil.rmtree(out, ignore_errors=True)
        self.assertIn("/sys/class/chromeos/cros_ec/version", tree)
        self.assertIn("/sys/module/cros_charge_control", tree)


class Laptop12thGen(FakeMachineTest):
    """An EC with Framework's own charge limit: cros_charge_control does not load."""

    profile = "laptop-12th-gen"

    def test_no_standard_thresholds_and_a_note_with_a_link(self):
        ids = {f.id for f in registry.detect(experimental=True)}
        self.assertFalse({START_THRESHOLD, END_THRESHOLD, "battery.charge_behaviour"} & ids)
        self.assertIn("keyboard.backlight", ids)
        note = next(c for c in doctor.notices() if c.title == FIRMWARE_NOTE)
        self.assertIn("framework_tool", note.detail)
        self.assertTrue(note.url.endswith("docs/vendors/framework.md"))

    def test_device(self):
        dev = device_info()
        self.assertEqual(dev.vendor_id, "framework")
        self.assertEqual(dev.display_name, "Framework Laptop (12th Gen Intel Core)")


if __name__ == "__main__":
    unittest.main()
