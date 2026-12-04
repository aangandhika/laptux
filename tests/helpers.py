"""Shared test fixtures: build a fake sysfs tree per test."""

import os
import shutil
import tempfile
import unittest

from laptux.core import demo, i18n, registry, sysfs


class FakeMachineTest(unittest.TestCase):
    profile = "ideapad-gaming-3"

    def setUp(self):
        i18n.setup("en")
        self.root = tempfile.mkdtemp(prefix="lc-test-")
        # The CLI reads ~/.config/laptux/ui.json: keep the developer's own preferences out of the tests.
        self._config = os.environ.get("XDG_CONFIG_HOME")
        os.environ["XDG_CONFIG_HOME"] = os.path.join(self.root, "config")
        registry.set_experimental(False)
        demo.build(self.profile, self.root)
        sysfs.set_root(self.root)

    def tearDown(self):
        sysfs.set_root("/")
        registry.set_experimental(False)
        if self._config is None:
            os.environ.pop("XDG_CONFIG_HOME", None)
        else:
            os.environ["XDG_CONFIG_HOME"] = self._config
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
