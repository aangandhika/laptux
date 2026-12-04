"""laptux/vendors/_template: a working starting point for a new vendor (SPEC.md §2, §20)."""

import os

from laptux import helper
from laptux.core import doctor, model, plugins, registry
from laptux.core.device import device_info
from laptux.core.plugins import Vendor
from laptux.core.privileged import EXIT_OK
from laptux.vendors import _template as template
from laptux.vendors._template.backends import PLATFORM, ExampleFnLock
from tests.helpers import FakeMachineTest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TemplatePlugin(FakeMachineTest):
    """Loaded on purpose on the generic laptop, whose DMI vendor is the template's "Example Computer Co."."""

    profile = "generic-only"

    def setUp(self):
        super().setUp()
        self._saved = plugins._cache
        self.write(f"{PLATFORM}/fn_lock", "0")

    def tearDown(self):
        plugins._cache = self._saved
        super().tearDown()

    def use_template(self):
        plugins._cache = [template]

    def test_never_loaded_by_itself(self):
        plugins._cache = None
        self.assertNotIn("example", [p.VENDOR.id for p in plugins.vendor_plugins()])
        self.assertIsNone(registry.resolve("keyboard.fn_lock"))

    def test_contract(self):
        self.assertIsInstance(template.VENDOR, Vendor)
        for feature_id, backends in template.BACKENDS.items():
            self.assertIn(feature_id, model.FEATURE_IDS)
            self.assertTrue(any(rule.feature_id == feature_id for rule in template.WRITE_MANIFEST), feature_id)
            for backend in backends:
                self.assertEqual(backend.id, feature_id)
        self.assertTrue(template.DEVICES.series)

    def test_works_as_a_plugin(self):
        self.use_template()
        self.assertIsInstance(registry.resolve("keyboard.fn_lock"), ExampleFnLock)
        self.assertEqual(helper.main(["set", "keyboard.fn_lock", "on"]), EXIT_OK)
        self.assertEqual(self.read(f"{PLATFORM}/fn_lock"), "1")

    def test_naming_and_checks(self):
        self.use_template()
        dev = device_info()
        self.assertEqual(dev.display_name, "Example Laptop 14")
        self.assertEqual(dev.machine_type, "EX14")
        notice = next(c for c in doctor.notices() if "example_laptop" in c.title)
        self.assertTrue(notice.url.endswith("docs/vendors/_template.md"))

    def test_docs_template_exists(self):
        self.assertTrue(os.path.isfile(os.path.join(ROOT, "docs", "vendors", "_template.md")))
