import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from laptux import helper
from laptux.core import commands, demo, manifest, registry, state, sysfs
from laptux.core.privileged import EXIT_INVALID, EXIT_OK, EXIT_UNSUPPORTED, EXIT_USAGE, explain_exit
from tests.helpers import FakeMachineTest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

STATE = "/var/lib/laptux/state.json"


class HelperTest(FakeMachineTest):
    def test_set_persists_and_applies(self):
        self.assertEqual(helper.main(["set", "battery.charge_mode", "rapid"]), EXIT_OK)
        self.assertIn("[Fast]", self.read("/sys/class/power_supply/BAT0/charge_types"))
        saved = json.loads(self.read(STATE))
        self.assertEqual(saved["settings"], {"battery.charge_mode": "rapid"})

    def test_non_persistent_setting_not_saved(self):
        self.assertEqual(helper.main(["set", "keyboard.fn_lock", "on"]), EXIT_OK)
        self.assertEqual(state.load()["settings"], {})

    def test_rejects_unknown_ids_and_bad_values(self):
        self.assertEqual(helper.main(["set", "../../etc/passwd", "1"]), EXIT_INVALID)
        self.assertEqual(helper.main(["set", "battery.nope", "1"]), EXIT_INVALID)
        self.assertEqual(helper.main(["set", "battery.charge_mode", "x; rm -rf /"]), EXIT_INVALID)
        self.assertEqual(helper.main(["set", "battery.charge_mode", "turbo"]), EXIT_INVALID)
        self.assertEqual(helper.main(["set", "battery.charge_end_threshold", "80"]), EXIT_UNSUPPORTED)

    def test_refuses_user_level_settings(self):
        # power-profiles-daemon and gsettings must be changed as the user, never as root
        self.assertEqual(helper.main(["set", "power.profile", "performance"]), EXIT_INVALID)
        self.assertEqual(helper.main(["set", "input.touchpad", "disabled"]), EXIT_INVALID)

    def test_usage(self):
        self.assertNotEqual(helper.main([]), EXIT_OK)
        self.assertNotEqual(helper.main(["restore", "--wait", "abc"]), EXIT_OK)
        self.assertNotEqual(helper.main(["set-restore", "maybe"]), EXIT_OK)

    def test_restore_reapplies_saved_values(self):
        helper.main(["set", "battery.charge_mode", "conservation"])
        helper.main(["set", "usb.always_on", "on"])
        # Simulate firmware forgetting everything
        self.write("/sys/class/power_supply/BAT0/charge_types", "Fast [Standard] Long_Life")
        self.write("/sys/bus/platform/devices/VPC2004:00/usb_charging", "0")
        self.assertEqual(helper.main(["restore"]), EXIT_OK)
        self.assertIn("[Long_Life]", self.read("/sys/class/power_supply/BAT0/charge_types"))
        self.assertEqual(self.read("/sys/bus/platform/devices/VPC2004:00/usb_charging"), "1")

    def test_restore_can_be_disabled(self):
        helper.main(["set", "battery.charge_mode", "conservation"])
        self.assertEqual(helper.main(["set-restore", "off"]), EXIT_OK)
        self.write("/sys/class/power_supply/BAT0/charge_types", "Fast [Standard] Long_Life")
        helper.main(["restore"])
        self.assertIn("[Standard]", self.read("/sys/class/power_supply/BAT0/charge_types"))

    def test_restore_skips_missing_hardware(self):
        data = state.load()
        data["settings"] = {"battery.charge_end_threshold": "80", "nonsense.id": "1"}
        state.save(data)
        self.assertEqual(helper.main(["restore"]), EXIT_OK)

    def test_corrupt_state_file(self):
        self.write(STATE, "{not json")
        self.assertEqual(state.load()["settings"], {})
        self.assertEqual(helper.main(["restore"]), EXIT_OK)

    def test_explain_exit(self):
        self.assertIn("cancelled", explain_exit(126, ""))
        self.assertEqual(explain_exit(5, "laptux-helper: boom\n"), "boom")


class HelperRejections(FakeMachineTest):
    """SPEC.md §10 and §21: every refusal of the helper has a test."""

    profile = "thinkpad-t14"
    END = "/sys/class/power_supply/BAT0/charge_control_end_threshold"
    START = "/sys/class/power_supply/BAT0/charge_control_start_threshold"

    def test_unknown_feature(self):
        self.assertEqual(helper.main(["set", "battery.unknown", "1"]), EXIT_INVALID)
        self.assertEqual(helper.main(["set", "nonsense", "1"]), EXIT_INVALID)

    def test_value_out_of_range(self):
        self.assertEqual(helper.main(["set", "battery.charge_end_threshold", "101"]), EXIT_INVALID)
        self.assertEqual(helper.main(["set", "battery.charge_start_threshold", "-1"]), EXIT_INVALID)
        self.assertEqual(helper.main(["set", "battery.charge_end_threshold", "lots"]), EXIT_INVALID)
        self.assertEqual(self.read(self.END), "80")

    def test_start_not_below_end(self):
        self.assertEqual(helper.main(["set", "battery.charge_start_threshold", "80",
                                      "battery.charge_end_threshold", "80"]), EXIT_INVALID)
        self.assertEqual(helper.main(["set", "battery.charge_start_threshold", "85"]), EXIT_INVALID)  # end is 80
        self.assertEqual(helper.main(["set", "battery.charge_end_threshold", "70"]), EXIT_INVALID)  # start is 75
        self.assertEqual((self.read(self.START), self.read(self.END)), ("75", "80"))
        # Both together, in either order on the command line: written in a safe order.
        self.assertEqual(helper.main(["set", "battery.charge_end_threshold", "95",
                                      "battery.charge_start_threshold", "90"]), EXIT_OK)
        self.assertEqual((self.read(self.START), self.read(self.END)), ("90", "95"))

    def test_path_like_values(self):
        for value in ("../../etc/shadow", "/etc/shadow", "80;reboot", "$(id)", "a b"):
            self.assertEqual(helper.main(["set", "battery.charge_behaviour", value]), EXIT_INVALID, value)

    def test_value_outside_hardware_choices(self):
        self.assertEqual(helper.main(["set", "battery.charge_behaviour", "turbo"]), EXIT_INVALID)
        self.assertEqual(helper.main(["set", "power.profile", "max-power"]), EXIT_INVALID)
        self.assertEqual(helper.main(["set", "keyboard.backlight", "7"]), EXIT_INVALID)

    def test_symlink_out_of_sys_is_refused(self):
        os.makedirs(self.path("/etc"), exist_ok=True)
        self.write("/etc/target", "untouched")
        os.unlink(self.path(self.END))
        os.symlink(self.path("/etc/target"), self.path(self.END))
        self.assertEqual(helper.main(["set", "battery.charge_end_threshold", "90"]), EXIT_INVALID)
        self.assertEqual(self.read("/etc/target"), "untouched")

    def test_writes_outside_the_manifest_are_refused(self):
        guard = manifest.path_guard("keyboard.fn_lock")
        with self.assertRaises(manifest.ManifestError):
            guard(sysfs.current(), self.path(self.END))
        with self.assertRaises(manifest.ManifestError):
            guard(sysfs.current(), self.path("/sys/bus/platform/devices/VPC2004:00/../../../etc/fn_lock"))

    def test_settings_without_a_manifest_rule_are_refused(self):
        feature = registry.resolve("battery.charge_behaviour")
        with mock.patch.object(manifest, "rules_for", return_value=[]):
            with self.assertRaises(manifest.ManifestError):
                manifest.check_value(feature, "auto")


class HelperProcess(unittest.TestCase):
    def test_environment_root_is_ignored(self):
        root = tempfile.mkdtemp(prefix="laptux-env-")
        try:
            demo.build("ideapad-gaming-3", root)
            before = open(os.path.join(root, "sys/bus/platform/devices/VPC2004:00/fn_lock")).read()
            env = dict(os.environ, LAPTUX_SYSFS_ROOT=root)
            proc = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "bin", "laptux-helper"), "set",
                                   "keyboard.fn_lock", "on"], env=env, capture_output=True, text=True)
            if os.geteuid() != 0:
                self.assertEqual(proc.returncode, EXIT_USAGE, proc.stderr)
                self.assertIn("must be run as root", proc.stderr)
            after = open(os.path.join(root, "sys/bus/platform/devices/VPC2004:00/fn_lock")).read()
            self.assertEqual(before, after)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_launcher_uses_isolated_python(self):
        with open(os.path.join(ROOT, "bin", "laptux-helper"), encoding="utf-8") as handle:
            self.assertEqual(handle.readline().strip(), "#!/usr/bin/python3 -I")

    def test_trusted_commands(self):
        with commands.trusted({"env"}):
            with self.assertRaises(commands.CommandError):
                commands.run(["sh", "-c", "true"])
            with self.assertRaises(commands.CommandError):
                commands.run(["/bin/env"])
            lines = commands.run(["env"]).stdout.split()
        self.assertEqual(sorted(line.split("=")[0] for line in lines), ["LC_ALL", "PATH"])


if __name__ == "__main__":
    unittest.main()
