"""Gigabyte plugin (PK-V10): AERO and AORUS laptops through the out-of-tree gigabyte-laptop-wmi."""

import shutil
import unittest
import unittest.mock
from types import SimpleNamespace

from laptux import helper
from laptux.backends.generic.sensors import read_sensors
from laptux.core import doctor, manifest, plugins, registry, report, state
from laptux.core.device import DeviceInfo, device_info
from laptux.core.features import EXPERIMENTAL
from laptux.core.model import END_THRESHOLD
from laptux.core.privileged import EXIT_INVALID, EXIT_OK, EXIT_UNSUPPORTED
from laptux.vendors import gigabyte
from laptux.vendors.gigabyte.backends import ChargeLimit, FanMode
from tests.helpers import FakeMachineTest

NEW = "/sys/devices/platform/aorus_laptop"  # gigabyte-laptop-wmi 0.0.3 and later
OLD = "/sys/devices/platform/gigabyte_laptop"  # before September 2024


class Vendor(unittest.TestCase):
    def test_matches_gigabyte(self):
        self.assertTrue(gigabyte.VENDOR.matches("GIGABYTE"))
        self.assertFalse(gigabyte.VENDOR.matches("ASUSTeK COMPUTER INC."))
        self.assertIn("gigabyte", [p.VENDOR.id for p in plugins.vendor_plugins()])

    def test_naming(self):
        cases = [
            (("AORUS 16X ASG", "AORUS"), ("AORUS 16X ASG", "aorus")),
            (("AERO 16 XE5", "AERO"), ("AERO 16 XE5", "aero")),
            (("AERO 16X", "GIGABYTE AERO"), ("AERO 16X", "aero")),
            (("G6X 9KG", "GIGABYTE GAMING"), ("Gigabyte G6X 9KG", "gaming")),
            (("U4 UD", "U4"), ("Gigabyte U4 UD", "gigabyte")),
        ]
        for (product, family), (display, series) in cases:
            with self.subTest(product):
                info = DeviceInfo(vendor="GIGABYTE", product_name=product, product_family=family)
                self.assertEqual((info.display_name, info.series, info.machine_type), (display, series, ""))


class ModuleCheck(unittest.TestCase):
    def test_points_to_the_module_when_it_is_missing(self):
        aorus = DeviceInfo(vendor="GIGABYTE", product_name="AORUS 16X ASG", product_family="AORUS")
        found = gigabyte.checks(aorus, SimpleNamespace(modules=["i915"]), {})
        self.assertEqual([c.title for c in found], ["gigabyte-laptop-wmi adds more settings"])
        self.assertTrue(found[0].url.endswith("vendors/gigabyte.md"))  # also on the dashboard
        for module in ("aorus_laptop", "gigabyte_laptop"):
            self.assertEqual(gigabyte.checks(aorus, SimpleNamespace(modules=[module]), {}), [])
        other = DeviceInfo(vendor="GIGABYTE", product_name="U4 UD", product_family="U4")
        self.assertEqual(gigabyte.checks(other, SimpleNamespace(modules=[]), {}), [])


class Aorus16X(FakeMachineTest):
    profile = "aorus-16x"
    node = NEW

    def set(self, feature_id: str, value: str) -> int:
        return helper.main(["set", "--experimental", feature_id, value])

    def test_hidden_without_experimental_features(self):
        self.assertIsNone(registry.resolve(END_THRESHOLD))
        self.assertIsNone(registry.resolve("fan.mode"))
        self.assertEqual(helper.main(["set", END_THRESHOLD, "80"]), EXIT_UNSUPPORTED)

    def test_charge_limit(self):
        feature = registry.resolve(END_THRESHOLD, experimental=True)
        self.assertIsInstance(feature, ChargeLimit)
        self.assertEqual((feature.tier, feature.persist, feature.bounds()), (EXPERIMENTAL, False, (60, 100, 1)))
        self.assertEqual(feature.get(), 80)
        self.assertEqual(self.set(END_THRESHOLD, "70"), EXIT_OK)
        self.assertEqual((self.read(f"{self.node}/charge_limit"), self.read(f"{self.node}/charge_mode")), ("70", "1"))
        self.assertEqual(self.set(END_THRESHOLD, "100"), EXIT_OK)  # normal charging
        self.assertEqual((self.read(f"{self.node}/charge_limit"), self.read(f"{self.node}/charge_mode")), ("70", "0"))
        self.assertEqual(feature.get(), 100)
        for value in ("59", "101", "eighty"):
            with self.subTest(value):
                self.assertEqual(self.set(END_THRESHOLD, value), EXIT_INVALID)
        self.assertEqual(state.load()["settings"], {})

    def test_fan_mode(self):
        feature = registry.resolve("fan.mode", experimental=True)
        self.assertIsInstance(feature, FanMode)
        self.assertEqual([c.value for c in feature.choices()], ["normal", "silent", "gaming"])
        self.assertEqual(feature.get(), "normal")
        self.assertEqual(self.set("fan.mode", "gaming"), EXIT_OK)
        self.assertEqual(self.read(f"{self.node}/fan_mode"), "2")
        self.assertEqual(self.set("fan.mode", "quiet"), EXIT_OK)  # an alias
        self.assertEqual(self.read(f"{self.node}/fan_mode"), "1")
        for value in ("custom", "auto-maximum", "fixed", "3"):
            with self.subTest(value):
                self.assertEqual(self.set("fan.mode", value), EXIT_INVALID)
        self.write(f"{self.node}/fan_mode", "4")  # set by another tool
        self.assertEqual(feature.describe_value(feature.get()), "Auto maximum")

    def test_sensors(self):
        labels = [r.label for r in read_sensors()]
        for label in ("Gigabyte · CPU", "Gigabyte · GPU", "Gigabyte · Mainboard", "Gigabyte · CPU fan",
                      "Gigabyte · GPU fan"):
            self.assertIn(label, labels)

    def test_manifest_has_only_the_three_files(self):
        patterns = [p for fid in (END_THRESHOLD, "fan.mode") for rule in manifest.rules_for(fid) for p in rule.paths]
        for name in ("charge_mode", "charge_limit", "fan_mode"):
            self.assertIn(f"{self.node}/{name}", patterns)
        forbidden = ("debug_method", "fan_curve", "fan_custom_speed", "gpu_boost")
        for rule in (r for plugin in plugins.vendor_plugins() for r in getattr(plugin, "WRITE_MANIFEST", ())):
            for path in rule.paths:
                self.assertFalse(any(name in path for name in forbidden), path)

    def test_the_helper_refuses_other_files(self):
        from laptux.helper.main import _write

        feature = registry.resolve("fan.mode", experimental=True)
        with unittest.mock.patch("laptux.vendors.gigabyte.backends.attr",
                                 return_value=self.path(f"{self.node}/debug_method")), \
                self.assertRaises(manifest.ManifestError):
            _write(feature, "gaming")
        self.assertEqual(self.read(f"{self.node}/debug_method"), "0")

    def test_device_and_diagnostics(self):
        dev = device_info()
        self.assertEqual((dev.vendor_id, dev.series, dev.display_name), ("gigabyte", "aorus", "AORUS 16X ASG"))
        self.assertIn("More Gigabyte settings are available", [c.title for c in doctor.notices()])
        registry.set_experimental(True)
        detail = {c.title: c for c in doctor.run_checks()}["gigabyte-laptop-wmi is in use"].detail
        self.assertIn("Fan mode", detail)

    def test_without_the_module(self):
        shutil.rmtree(self.path(self.node))
        shutil.rmtree(self.path("/sys/module/aorus_laptop"))
        self.assertIsNone(registry.resolve(END_THRESHOLD, experimental=True))
        self.assertIn("gigabyte-laptop-wmi adds more settings", [c.title for c in doctor.notices()])

    def test_capture(self):
        files, _dirs, _links = report.collect()
        for name in ("charge_mode", "charge_limit", "fan_mode"):
            self.assertIn(f"{self.node}/{name}", files)
        self.assertNotIn(f"{self.node}/debug_method", files)


class Aero15(FakeMachineTest):
    """The module before its rename: node gigabyte_laptop, charge_mode read back as the raw register."""

    profile = "aero-15"

    def test_old_node(self):
        limit = registry.resolve(END_THRESHOLD, experimental=True)
        self.assertEqual(limit.get(), 80)  # charge_mode reads 4: custom mode
        self.assertEqual(registry.resolve("fan.mode", experimental=True).get(), "silent")
        self.assertEqual(helper.main(["set", "--experimental", END_THRESHOLD, "60"]), EXIT_OK)
        self.assertEqual((self.read(f"{OLD}/charge_limit"), self.read(f"{OLD}/charge_mode")), ("60", "1"))
        self.assertEqual(helper.main(["set", "--experimental", "fan.mode", "normal"]), EXIT_OK)
        self.assertEqual(self.read(f"{OLD}/fan_mode"), "0")

    def test_device_and_sensors(self):
        dev = device_info()
        self.assertEqual((dev.vendor_id, dev.series, dev.display_name), ("gigabyte", "aero", "AERO 15 XC"))
        self.assertIn("Gigabyte · CPU fan", [r.label for r in read_sensors()])


if __name__ == "__main__":
    unittest.main()
