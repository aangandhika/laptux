import json
import unittest

from laptux import helper
from laptux.core import state
from laptux.core.privileged import EXIT_INVALID, EXIT_OK, EXIT_UNSUPPORTED, explain_exit
from tests.helpers import FakeMachineTest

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


if __name__ == "__main__":
    unittest.main()
