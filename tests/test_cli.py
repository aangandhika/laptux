import contextlib
import io
import json
import unittest

from laptux import cli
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

    def test_off_only_leaves_its_own_mode(self):
        # Conservation mode is on: `rapid off` must not turn it off.
        code, out, _err = run("rapid", "off")
        self.assertEqual(code, 0)
        self.assertIn("already off", out)
        self.assertEqual(run("get", "battery.charge_mode")[1].strip(), "conservation")
        self.assertEqual(run("conservation", "off")[0], 0)
        self.assertEqual(run("get", "battery.charge_mode")[1].strip(), "standard")
        self.assertEqual(run("conservation", "yes")[0], 0)
        self.assertEqual(run("get", "battery.charge_mode")[1].strip(), "conservation")

    def test_help_lists_every_command(self):
        from laptux import cli

        text = cli.build_parser().format_help()
        for name in ("status", "battery", "info", "list", "get", "set", "report", "doctor", *cli.SHORTCUTS):
            if name == "mode":  # listed as an alias of `profile`
                self.assertIn("Power mode: alias: mode", text)
            else:
                self.assertIn(f"\n  {name} ", text)
        self.assertIn("rapid on|off", text)
        self.assertIn("battery.charge_behaviour", text)
        self.assertIn("laptux rapid off", text)

    def test_errors(self):
        self.assertEqual(run("set", "battery.charge_mode", "turbo")[0], 3)
        self.assertEqual(run("get", "battery.charge_end_threshold")[0], 4)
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


class WithoutGtk(unittest.TestCase):
    """SPEC.md §11.4: the CLI works on systems without a display, so it never loads GTK."""

    def test_help_and_version_do_not_load_gtk(self):
        import os
        import subprocess
        import sys

        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        code = "\n".join([
            "import contextlib, io, sys",
            f"sys.path.insert(0, {root!r})",
            "from laptux.cli import main",
            "for argv in (['--help'], ['--version']):",
            "    with contextlib.suppress(SystemExit), contextlib.redirect_stdout(io.StringIO()):",
            "        main(argv)",
            "print('GTK' if 'gi' in sys.modules else 'no GTK')",
        ])
        proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        self.assertEqual(proc.stdout.strip(), "no GTK", proc.stderr)


if __name__ == "__main__":
    unittest.main()
