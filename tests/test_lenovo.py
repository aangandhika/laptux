"""The Lenovo plugin: naming, devices.toml and diagnostics (SPEC.md §9, §23 Phase 3)."""

import shutil
import tempfile
import unittest
from unittest import mock

import laptux.vendors.lenovo as lenovo
from laptux.core import demo, devices, doctor, registry, report, sysfs
from laptux.core.device import device_info
from tests.helpers import FakeMachineTest


def on_fixture(profile, read):
    """Run `read()` with the sysfs root on a copy of `profile`."""
    root = tempfile.mkdtemp(prefix="laptux-lenovo-")
    try:
        demo.build(profile, root)
        sysfs.set_root(root)
        return read()
    finally:
        sysfs.set_root("/")
        shutil.rmtree(root, ignore_errors=True)


class Naming(unittest.TestCase):
    def test_series_of_every_lenovo_fixture(self):
        expected = {"ideapad-gaming-3": "ideapad", "ideapad-gaming-3-real": "ideapad", "ideapad-legacy": "ideapad",
                    "legion-5": "legion", "thinkpad-t14": "thinkpad"}
        for profile, series in expected.items():
            with self.subTest(profile):
                found = on_fixture(profile, lambda: (device_info().series, device_info().vendor_id))
                self.assertEqual(found, (series, "lenovo"))

    def test_unknown_match_fields_are_refused(self):
        with self.assertRaises(ValueError):
            devices.parse({"device": [{"name": "x", "match": {"serial": "*"}}]})


class IdeapadGaming3(FakeMachineTest):
    profile = "ideapad-gaming-3"

    def test_model_notes_reach_diagnostics_and_reports(self):
        info = device_info()
        self.assertEqual(info.machine_type, "82K2")
        self.assertEqual(info.display_name, "Lenovo IdeaPad Gaming 3 15ACH6")
        titles = [check.title for check in doctor.run_checks()]
        self.assertIn("Vendor support: Lenovo", titles)
        self.assertIn("About the IdeaPad Gaming 3 15ACH6", titles)
        self.assertIn("Note: No MUX switch", report.text())


class IdeapadGaming3Recorded(IdeapadGaming3):
    """The same checks on the capture from the maintainer's laptop (docs/hardware/lenovo.md)."""

    profile = "ideapad-gaming-3-real"


class PerModelRules(FakeMachineTest):
    profile = "ideapad-legacy"  # has fan_mode

    def test_disable_and_labels_from_devices_toml(self):
        data = devices.parse({"device": [{
            "name": "IdeaPad 5 14ALC05",
            "match": {"product_version": "ideapad 5 14alc05"},
            "disable": ["fan.mode"],
            "labels": {"power.profile": {"subtitle": "Only three modes on this model."}},
        }]})
        self.assertIsNotNone(registry.resolve("fan.mode"))
        with mock.patch.object(lenovo, "DEVICES", data):
            self.assertIsNone(registry.resolve("fan.mode"))
            self.assertNotIn("fan.mode", [f.id for f in registry.detect()])
            self.assertEqual(registry.explain("fan.mode"), [("ideapad_laptop: fan_mode", "disabled for this model")])
            self.assertEqual(registry.resolve("power.profile").subtitle, "Only three modes on this model.")


class NotLenovo(FakeMachineTest):
    profile = "generic-only"

    def test_generic_naming(self):
        info = device_info()
        self.assertEqual(info.vendor_id, "")
        self.assertEqual(info.series, "")
        self.assertEqual(info.machine_type, "")
        self.assertEqual(info.display_name, "Example Laptop 14")
        titles = [check.title for check in doctor.run_checks()]
        self.assertIn("No vendor plugin for this laptop", titles)
        self.assertFalse(any("Lenovo" in title or "Rapid" in title for title in titles))


if __name__ == "__main__":
    unittest.main()
