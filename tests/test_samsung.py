"""Samsung plugin (PK-V01): Galaxy Books through the samsung-galaxybook driver."""

import contextlib
import io
import os
import shutil
import tarfile
import tempfile
import unittest

from laptux import cli, helper
from laptux.backends.generic.devices import KbdBacklightSysfs
from laptux.backends.generic.power import PlatformProfile
from laptux.core import doctor, manifest, plugins, registry, report, state
from laptux.core.device import DeviceInfo, device_info
from laptux.core.features import STABLE
from laptux.core.model import END_THRESHOLD, START_THRESHOLD
from laptux.core.privileged import EXIT_INVALID, EXIT_OK
from laptux.vendors import samsung
from tests.helpers import FakeMachineTest

FW = "/sys/devices/virtual/firmware-attributes/samsung-galaxybook/attributes"
FIRMWARE_SETTINGS = {"usb.always_on": "usb_charging", "power.on_lid_open": "power_on_lid_open",
                     "privacy.block_recording": "block_recording"}


def galaxy_book(**fields) -> DeviceInfo:
    values = {"vendor": "SAMSUNG ELECTRONICS CO., LTD.", "product_name": "960XGL",
              "product_family": "Galaxy Book4 Ultra"}
    values.update(fields)
    return DeviceInfo(**values)


class Vendor(unittest.TestCase):
    def test_matches_samsung_only(self):
        self.assertTrue(samsung.VENDOR.matches("SAMSUNG ELECTRONICS CO., LTD."))
        self.assertTrue(samsung.VENDOR.matches("Samsung Electronics Co., Ltd."))
        self.assertFalse(samsung.VENDOR.matches("LENOVO"))
        self.assertIn("samsung", [p.VENDOR.id for p in plugins.vendor_plugins()])

    def test_naming(self):
        dev = galaxy_book()
        self.assertEqual(dev.model, "Galaxy Book4 Ultra")
        self.assertEqual(dev.machine_type, "960XGL")
        self.assertEqual(dev.series, "galaxybook")
        self.assertEqual(dev.display_name, "Samsung Galaxy Book4 Ultra")

    def test_naming_without_a_family(self):
        dev = galaxy_book(product_family="")
        self.assertEqual(dev.display_name, "Samsung 960XGL")
        self.assertEqual(dev.machine_type, "")
        self.assertEqual(dev.series, "samsung")


class GalaxyBook4Ultra(FakeMachineTest):
    profile = "galaxy-book4-ultra"

    def test_device(self):
        dev = device_info()
        self.assertEqual(dev.vendor_id, "samsung")
        self.assertEqual(dev.display_name, "Samsung Galaxy Book4 Ultra")
        self.assertEqual(dev.machine_type, "960XGL")

    def test_standard_interfaces_through_the_generic_backends(self):
        found = {f.id: f for f in registry.detect(experimental=True)}
        self.assertIsInstance(found["power.profile"], PlatformProfile)
        self.assertIsInstance(found["keyboard.backlight"], KbdBacklightSysfs)
        self.assertEqual(found[END_THRESHOLD].get(), 80)
        self.assertNotIn(START_THRESHOLD, found)  # the driver has no start threshold

    def test_samsung_names_keep_every_power_mode_apart(self):
        feature = registry.resolve("power.profile")
        labels = [c.label for c in feature.choices()]
        self.assertEqual(labels, ["Silent", "Quiet", "Optimized", "High performance"])
        self.assertIn("Fn+F11", feature.subtitle)
        self.assertEqual(helper.main(["set", "power.profile", "low-power"]), EXIT_OK)
        self.assertEqual(self.read("/sys/firmware/acpi/platform_profile"), "low-power")

    def test_samsung_hints(self):
        self.assertIn("Battery Saver", registry.resolve(END_THRESHOLD).subtitle)
        self.assertIn("Fn+F9", registry.resolve("keyboard.backlight").subtitle)

    def test_missing_driver_shows_on_the_dashboard(self):
        self.assertFalse([c for c in doctor.notices() if "samsung-galaxybook" in c.title])
        shutil.rmtree(self.path("/sys/module/samsung_galaxybook"))
        notice = next(c for c in doctor.notices() if "samsung-galaxybook" in c.title)
        self.assertEqual(notice.level, doctor.WARN)
        self.assertTrue(notice.url.endswith("docs/vendors/samsung.md"))
        self.assertTrue(os.path.isdir(self.path("/sys/class/firmware-attributes/samsung-galaxybook/attributes")))


class FirmwareSettings(FakeMachineTest):
    profile = "galaxy-book4-ultra"

    def test_detected_stable_and_not_restored(self):
        found = {f.id: f for f in registry.detect()}
        for feature_id in FIRMWARE_SETTINGS:
            self.assertEqual(found[feature_id].tier, STABLE, feature_id)
            self.assertFalse(found[feature_id].persist, feature_id)
        self.assertIs(found["usb.always_on"].get(), True)
        self.assertIs(found["power.on_lid_open"].get(), True)
        self.assertIs(found["privacy.block_recording"].get(), False)

    def test_helper_writes_through_the_class_symlink(self):
        self.assertEqual(helper.main(["set", "privacy.block_recording", "on", "usb.always_on", "off"]), EXIT_OK)
        self.assertEqual(self.read(f"{FW}/block_recording/current_value"), "1")
        self.assertEqual(self.read(f"{FW}/usb_charging/current_value"), "0")
        self.assertEqual(state.load()["settings"], {})  # the firmware keeps them

    def test_helper_rejects_other_values(self):
        for value in ("2", "maybe", "../../type"):
            self.assertEqual(helper.main(["set", "power.on_lid_open", value]), EXIT_INVALID, value)
        self.assertEqual(self.read(f"{FW}/power_on_lid_open/current_value"), "1")

    def test_only_on_off_attributes_are_used(self):
        self.write(f"{FW}/power_on_lid_open/possible_values", "0;1;2")
        self.write(f"{FW}/usb_charging/type", "integer")
        ids = {f.id for f in registry.detect()}
        self.assertNotIn("power.on_lid_open", ids)
        self.assertNotIn("usb.always_on", ids)

    def test_manifest_guards_every_write(self):
        from laptux.helper.main import _write

        feature = registry.resolve("power.on_lid_open")
        feature._field = lambda field: self.path(f"{FW}/usb_charging/{field}")  # a backend gone wrong
        with self.assertRaises(manifest.ManifestError):
            _write(feature, False)

    def test_cli(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(cli.main(["--no-color", "set", "privacy.block_recording", "on"]), 0)
        self.assertIn("Block camera and microphone: On", out.getvalue())
        self.assertIn("power.on_lid_open", cli.build_parser().format_help())

    def test_capture_keeps_the_firmware_attributes(self):
        out = tempfile.mkdtemp(prefix="laptux-capture-")
        try:
            with tarfile.open(report.capture(out)) as archive:
                tree = next(archive.extractfile(m).read().decode() for m in archive.getmembers()
                            if m.name.endswith("tree.toml"))
        finally:
            shutil.rmtree(out, ignore_errors=True)
        self.assertIn("/sys/class/firmware-attributes/samsung-galaxybook/attributes/block_recording/current_value", tree)
        self.assertIn("/sys/module/samsung_galaxybook", tree)


if __name__ == "__main__":
    unittest.main()
