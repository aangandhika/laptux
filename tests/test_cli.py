import contextlib
import io
import json
import unittest

from lenovo_control import cli

from tests.helpers import FakeMachineTest


def run(*args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(["--no-color", *args])
    return code, out.getvalue(), err.getvalue()


class CliTest(FakeMachineTest):
    def test_status_json(self):
        code, out, _err = run("status", "--json")
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["device"]["model"], "IdeaPad Gaming 3 15ACH6")
        ids = {f["id"]: f for f in data["features"]}
        self.assertEqual(ids["battery.charge_mode"]["value"], "conservation")
        self.assertEqual(ids["battery.charge_mode"]["choices"], ["standard", "conservation", "rapid"])

    def test_status_text_explains_conservation(self):
        code, out, _err = run("status")
        self.assertEqual(code, 0)
        self.assertIn("running directly from the adapter", out)

    def test_shortcuts(self):
        self.assertEqual(run("conservation")[1].strip(), "on")
        self.assertEqual(run("rapid", "on")[0], 0)
        self.assertEqual(run("get", "battery.charge_mode")[1].strip(), "rapid")
        self.assertEqual(run("conservation")[1].strip(), "off")
        self.assertEqual(run("rapid", "off")[0], 0)
        self.assertEqual(run("get", "battery.charge_mode")[1].strip(), "standard")
        self.assertEqual(run("rapid", "maybe")[0], 3)

    def test_errors(self):
        self.assertEqual(run("set", "battery.charge_mode", "turbo")[0], 3)
        self.assertEqual(run("get", "battery.thresholds")[0], 4)
        self.assertEqual(run("get", "nope.nope")[0], 4)

    def test_indonesian(self):
        code, out, _err = run("--lang", "id", "status")
        self.assertEqual(code, 0)
        self.assertIn("Mode pengisian", out)
        self.assertIn("Mode Konservasi", out)

    def test_battery_and_info(self):
        self.assertIn("Design capacity", run("battery")[1])
        self.assertIn("GeForce RTX 3050", run("info")[1])
        self.assertEqual(run("doctor")[0], 0)
        self.assertIn("battery.charge_mode = conservation", run("doctor", "--report")[1])


if __name__ == "__main__":
    unittest.main()
