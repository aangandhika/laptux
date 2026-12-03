"""`laptux report` and `laptux report --capture` (SPEC.md §11.4, §21)."""

import contextlib
import datetime
import io
import json
import os
import shutil
import tarfile
import tempfile
import unittest

from laptux import cli
from laptux.core import fixtures, registry, report, sysfs
from tests.helpers import FakeMachineTest

SECRETS = {
    "/sys/class/dmi/id/product_serial": "PF2ABCDE",
    "/sys/class/dmi/id/board_serial": "L1HF123456",
    "/sys/class/dmi/id/chassis_serial": "CHS987654",
    "/sys/class/dmi/id/product_uuid": "4c4c4544-0042-3510-8051-b4c04f4b3333",
    "/sys/class/power_supply/BAT0/serial_number": "SN-1234",
    "/sys/class/net/wlan0/address": "a4:c3:f0:11:22:33",
}


def run(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = cli.main(list(argv))
    return code, out.getvalue()


class ReportTest(FakeMachineTest):
    profile = "ideapad-gaming-3"

    def test_text_explains_every_backend(self):
        code, text = run("report")
        self.assertEqual(code, 0)
        self.assertIn("battery.charge_mode = conservation", text)
        self.assertIn("[power_supply: charge_types]", text)
        self.assertIn("ideapad_laptop: conservation_mode: not available", text)
        self.assertIn("Vendor plugins: lenovo", text)
        self.assertIn("CPU · Tctl", text)

    def test_json(self):
        code, out = run("report", "--json")
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["vendor_plugins"], ["lenovo"])
        charge = next(f for f in data["features"] if f["id"] == "battery.charge_mode")
        self.assertEqual(charge["backend"], "power_supply: charge_types")
        self.assertIn({"backend": "ideapad_laptop: conservation_mode", "status": "not available"}, charge["candidates"])
        self.assertTrue(data["sensors"])
        self.assertNotIn("serial", json.dumps(data["device"]).lower())


class CaptureTest(FakeMachineTest):
    profile = "thinkpad-t14"

    def setUp(self):
        super().setUp()
        for path, value in SECRETS.items():
            self.write(path, value + "\n")
        # A MAC address inside a file that is on the allow-list must be replaced too.
        self.write("/sys/class/power_supply/BAT0/model_name", "5B10W51867 a4:c3:f0:11:22:33\n")
        self.out = tempfile.mkdtemp(prefix="laptux-capture-")

    def tearDown(self):
        shutil.rmtree(self.out, ignore_errors=True)
        super().tearDown()

    def _archive(self):
        path = report.capture(self.out, now=datetime.datetime(2026, 12, 3, 12, 0, 0))
        with tarfile.open(path) as archive:
            names = archive.getnames()
            contents = {name: archive.extractfile(name).read().decode("utf-8") for name in names}
        return path, contents

    def test_no_serial_numbers_uuids_or_mac_addresses(self):
        _path, contents = self._archive()
        everything = "\n".join(contents.values())
        for path, value in SECRETS.items():
            self.assertNotIn(value, everything, path)
            self.assertNotIn(os.path.basename(path) + '"', everything, path)
        self.assertNotIn("a4:c3:f0", everything)
        self.assertIn("<mac removed>", everything)

    def test_archive_is_a_fixture(self):
        path, contents = self._archive()
        self.assertTrue(os.path.basename(path).startswith("laptux-capture-thinkpad-t14-gen-4-"))
        self.assertEqual(sorted(contents), ["thinkpad-t14-gen-4/manifest.toml", "thinkpad-t14-gen-4/tree.toml"])
        detected_here = sorted(f.id for f in registry.detect())
        # Unpack it as a fixture and probe it: the same features must show up.
        base = tempfile.mkdtemp(prefix="laptux-fixture-")
        try:
            target = os.path.join(base, "lenovo")
            with tarfile.open(path) as archive:
                archive.extractall(target, filter="data")
            fixture = fixtures.available(base)["thinkpad-t14-gen-4"]
            self.assertFalse(fixture.synthetic)
            self.assertEqual(fixture.manifest["vendor"], "lenovo")
            root = os.path.join(base, "tree")
            fixtures.build(fixture, root)
            sysfs.set_root(root)
            self.assertEqual(sorted(f.id for f in registry.detect()), detected_here)
        finally:
            sysfs.set_root(self.root)
            shutil.rmtree(base, ignore_errors=True)

    def test_cli_capture(self):
        code, out = run("report", "--capture", self.out)
        self.assertEqual(code, 0)
        self.assertIn("tar -tzvf", out)
        self.assertEqual(len(os.listdir(self.out)), 1)


if __name__ == "__main__":
    unittest.main()
