"""The recorded laptops in tests/fixtures/sysfs (SPEC.md §15)."""

import os
import re
import shutil
import tempfile
import time
import unittest

from laptux.core import demo, fixtures, registry, sysfs

SECRET_FILES = ("product_serial", "board_serial", "chassis_serial", "product_uuid")
MAC = re.compile(r"\b[0-9a-fA-F]{2}(?::[0-9a-fA-F]{2}){5}\b")
UUID = re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b")


class FixtureContract(unittest.TestCase):
    def test_v1_fixtures_exist(self):
        found = fixtures.available()
        for name in ("ideapad-gaming-3", "ideapad-legacy", "legion-5", "thinkpad-t14", "generic-only", "msi-mainline",
                     "msi-dkms"):
            self.assertIn(name, found)

    def test_manifests_are_complete(self):
        for name, fixture in fixtures.available().items():
            manifest = fixture.manifest
            self.assertEqual(manifest.get("name"), name)
            self.assertEqual(manifest.get("vendor"), fixture.vendor, name)
            self.assertIsInstance(manifest.get("synthetic"), bool, name)
            self.assertTrue(manifest.get("description"), name)
            self.assertTrue(manifest.get("source"), name)

    def test_no_serial_numbers_uuids_or_mac_addresses(self):
        for name, fixture in fixtures.available().items():
            tree = fixture.tree()
            for path, content in tree.get("files", {}).items():
                self.assertNotIn(os.path.basename(path), SECRET_FILES, f"{name}: {path}")
                self.assertIsNone(MAC.search(content), f"{name}: MAC address in {path}")
                self.assertIsNone(UUID.search(content), f"{name}: UUID in {path}")
                self.assertNotEqual(os.path.basename(path), "address", f"{name}: {path}")

    def test_demo_profiles_are_the_fixtures(self):
        self.assertEqual(set(demo.PROFILES), set(fixtures.available()))
        self.assertIn(demo.DEFAULT_PROFILE, demo.PROFILES)


class ProbeTime(unittest.TestCase):
    """SPEC.md §12: probing every feature on a fixture takes at most 300 ms."""

    def test_probe_is_fast(self):
        for name in fixtures.available():
            root = tempfile.mkdtemp(prefix="laptux-probe-")
            try:
                demo.build(name, root)
                sysfs.set_root(root)
                started = time.perf_counter()
                for feature in registry.detect(experimental=True):
                    feature.get()
                    feature.choices()
                elapsed = time.perf_counter() - started
                self.assertLess(elapsed, 0.3, f"{name}: probing took {elapsed * 1000:.0f} ms")
            finally:
                sysfs.set_root("/")
                shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
