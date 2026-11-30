"""Shared test fixtures: build a fake sysfs tree per test."""

import os
import shutil
import tempfile
import unittest

from lenovo_control import demo, i18n, sysfs


class FakeMachineTest(unittest.TestCase):
    profile = "ideapad-gaming-3"

    def setUp(self):
        i18n.setup("en")
        self.root = tempfile.mkdtemp(prefix="lc-test-")
        demo.build(self.profile, self.root)
        sysfs.set_root(self.root)

    def tearDown(self):
        sysfs.set_root("/")
        shutil.rmtree(self.root, ignore_errors=True)

    def path(self, virtual):
        return os.path.join(self.root, virtual.lstrip("/"))

    def read(self, virtual):
        with open(self.path(virtual), encoding="utf-8") as handle:
            return handle.read().strip()

    def write(self, virtual, content):
        os.makedirs(os.path.dirname(self.path(virtual)), exist_ok=True)
        with open(self.path(virtual), "w", encoding="utf-8") as handle:
            handle.write(content)
