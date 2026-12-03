"""Registry order and the vendor plugin contract (SPEC.md §8, §9, §15)."""

import ast
import os
import types
import unittest

from laptux.backends.generic.battery import ChargeTypes
from laptux.backends.generic.power import PlatformProfile
from laptux.core import model, plugins, registry
from laptux.core.features import EXPERIMENTAL, TOGGLE, Feature
from laptux.core.plugins import Vendor
from tests.helpers import FakeMachineTest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class _AlwaysThere(Feature):
    id = "power.profile"
    kind = TOGGLE
    backend = "test vendor backend"

    def available(self):
        return True

    def get(self):
        return True


class _Experimental(_AlwaysThere):
    id = "fan.boost"
    tier = EXPERIMENTAL
    backend = "test experimental backend"


def fake_plugin(sys_vendor: str, backends: dict) -> types.ModuleType:
    module = types.ModuleType("laptux.vendors.fake")
    module.VENDOR = Vendor(id="fake", name="Fake", sys_vendors=(sys_vendor,))
    module.BACKENDS = backends
    return module


class RegistryOrder(FakeMachineTest):
    profile = "ideapad-gaming-3"  # DMI vendor LENOVO

    def setUp(self):
        super().setUp()
        self._saved = plugins._cache

    def tearDown(self):
        plugins._cache = self._saved
        super().tearDown()

    def test_vendor_backend_is_tried_before_generic(self):
        plugins._cache = [fake_plugin("LENOVO", {"power.profile": [_AlwaysThere]})]
        self.assertIsInstance(registry.resolve("power.profile"), _AlwaysThere)
        self.assertEqual(registry.candidates("power.profile")[0], _AlwaysThere)

    def test_generic_is_used_when_no_vendor_matches(self):
        from laptux.backends import generic

        plugins._cache = [fake_plugin("Micro-Star International", {"power.profile": [_AlwaysThere]})]
        feature = registry.resolve("power.profile")
        self.assertNotIsInstance(feature, _AlwaysThere)
        self.assertIn(type(feature), generic.BACKENDS["power.profile"])
        self.assertIn(PlatformProfile, registry.candidates("power.profile"))

    def test_standard_interface_wins_over_the_legacy_vendor_one(self):
        # The IdeaPad has both charge_types and conservation_mode: the legacy backend steps aside.
        self.assertIsInstance(registry.resolve("battery.charge_mode"), ChargeTypes)

    def test_experimental_features_stay_hidden_until_enabled(self):
        plugins._cache = [fake_plugin("LENOVO", {"fan.boost": [_Experimental]})]
        self.assertNotIn("fan.boost", [f.id for f in registry.detect()])
        self.assertIn("fan.boost", [f.id for f in registry.detect(experimental=True)])

    def test_explain_lists_every_candidate(self):
        rows = dict(registry.explain("battery.charge_mode"))
        self.assertEqual(rows["power_supply: charge_types"], "used")
        self.assertEqual(rows["ideapad_laptop: conservation_mode"], "not available")


class VendorLabels(FakeMachineTest):
    """SPEC.md §9: a vendor's wording replaces the generic labels on its own laptops only."""

    profile = "ideapad-gaming-3"

    def test_lenovo_wording(self):
        labels = {c.value: c.label for c in registry.resolve("battery.charge_mode").choices()}
        self.assertEqual(labels["conservation"], "Conservation mode")
        self.assertEqual(labels["rapid"], "Rapid Charge")
        self.assertIn("Fn+Q", registry.resolve("power.profile").subtitle)
        self.assertEqual(registry.choice_label(registry.resolve("battery.charge_mode"), "rapid", ""), "Rapid Charge")


class GenericLabels(FakeMachineTest):
    profile = "generic-only"

    def test_generic_wording(self):
        self.write("/sys/class/power_supply/BAT0/charge_types", "Fast [Standard] Long_Life")
        labels = {c.value: c.label for c in registry.resolve("battery.charge_mode").choices()}
        self.assertEqual(labels["conservation"], "Long life")
        self.assertEqual(labels["rapid"], "Fast charging")
        self.assertNotIn("Fn+Q", registry.resolve("power.profile").subtitle)


class FeatureIds(unittest.TestCase):
    def test_ids_are_vendor_neutral_and_unique(self):
        self.assertEqual(len(model.FEATURE_IDS), len(set(model.FEATURE_IDS)))
        for feature_id in model.FEATURE_IDS + model.INFO_IDS:
            self.assertTrue(model.valid_id(feature_id), feature_id)
            self.assertNotIn("lenovo", feature_id)

    def test_every_backend_serves_a_known_id(self):
        from laptux.backends import generic

        tables = [generic.BACKENDS] + [plugin.BACKENDS for plugin in plugins.vendor_plugins()]
        for table in tables:
            for feature_id, backends in table.items():
                self.assertIn(feature_id, model.FEATURE_IDS)
                for backend in backends:
                    self.assertEqual(backend.id, feature_id, backend)


class PluginContract(unittest.TestCase):
    """Vendor plugins import only from laptux.core and laptux.backends.generic (SPEC.md §8)."""

    def test_plugins_import_only_core_and_generic(self):
        vendors_dir = os.path.join(ROOT, "laptux", "vendors")
        for directory, _dirs, files in os.walk(vendors_dir):
            vendor = os.path.relpath(directory, vendors_dir).split(os.sep)[0]
            for name in files:
                if not name.endswith(".py") or directory == vendors_dir:
                    continue
                path = os.path.join(directory, name)
                package = os.path.relpath(directory, ROOT).replace(os.sep, ".")
                for node in ast.walk(ast.parse(open(path, encoding="utf-8").read())):
                    if isinstance(node, ast.ImportFrom) and node.level:
                        base = package.split(".")[: len(package.split(".")) - node.level + 1]
                        target = ".".join(base + ([node.module] if node.module else []))
                        allowed = (target.startswith("laptux.core") or target.startswith("laptux.backends.generic")
                                   or target.startswith(f"laptux.vendors.{vendor}"))
                        self.assertTrue(allowed, f"{path}: imports {target}")
                    elif isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("laptux"):
                        self.fail(f"{path}: use relative imports ({node.module})")

    def test_every_plugin_declares_the_contract(self):
        found = plugins.vendor_plugins()
        self.assertIn("lenovo", [p.VENDOR.id for p in found])
        for plugin in found:
            self.assertIsInstance(plugin.VENDOR, Vendor)
            self.assertIsInstance(plugin.BACKENDS, dict)


if __name__ == "__main__":
    unittest.main()
