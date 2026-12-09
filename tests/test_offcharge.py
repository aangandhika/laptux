"""Charge to full while off: the helper lifts the charging mode at power off, restore puts it back."""

import unittest
from types import SimpleNamespace
from unittest import mock

from laptux import helper
from laptux.core import offcharge, registry, state
from laptux.core.commands import CommandError, DemoStore
from laptux.core.privileged import EXIT_OK
from tests.helpers import FakeMachineTest

MODE = "/sys/class/power_supply/BAT0/charge_types"
LIFTED = {"battery.charge_mode": "conservation"}


class FullChargeWhileOff(FakeMachineTest):
    def setUp(self):
        super().setUp()
        self.assertEqual(helper.main(["set", "battery.charge_mode", "conservation"]), EXIT_OK)
        self.assertEqual(helper.main(["set-full-charge-off", "on"]), EXIT_OK)
        DemoStore.set("job:poweroff", True)

    def test_offered_where_the_mode_can_be_lifted(self):
        feature = registry.resolve("battery.charge_mode")
        self.assertTrue(offcharge.offered(feature, [c.value for c in feature.choices()]))
        self.assertFalse(offcharge.offered(feature, ["standard", "rapid"]))
        self.assertFalse(offcharge.offered(feature, ["conservation"]))
        self.assertFalse(offcharge.offered(None, ["standard", "conservation"]))

    def test_power_off_lifts_the_mode_and_remembers_it(self):
        self.assertEqual(helper.main(["shutdown"]), EXIT_OK)
        self.assertIn("[Standard]", self.read(MODE))
        saved = state.load()
        self.assertEqual(saved["lifted"], LIFTED)
        self.assertEqual(saved["settings"]["battery.charge_mode"], "conservation")  # the user's choice stays

    def test_next_start_puts_it_back(self):
        helper.main(["shutdown"])
        self.assertEqual(helper.main(["restore"]), EXIT_OK)
        self.assertIn("[Long_Life]", self.read(MODE))
        self.assertEqual(state.load()["lifted"], {})

    def test_put_back_even_with_restoring_off(self):
        helper.main(["set-restore", "off"])
        helper.main(["shutdown"])
        helper.main(["restore"])
        self.assertIn("[Long_Life]", self.read(MODE))
        self.assertEqual(state.load()["lifted"], {})

    def test_put_back_without_a_saved_setting(self):
        # Set in the firmware before Laptux saved anything (or state.json was purged)
        state.forget("battery.charge_mode")
        helper.main(["shutdown"])
        self.assertEqual(state.load()["lifted"], LIFTED)
        helper.main(["restore"])
        self.assertIn("[Long_Life]", self.read(MODE))

    def test_reboot_keeps_the_mode(self):
        DemoStore.set("job:poweroff", False)
        self.assertEqual(helper.main(["shutdown"]), EXIT_OK)
        self.assertIn("[Long_Life]", self.read(MODE))
        self.assertEqual(state.load()["lifted"], {})

    def test_nothing_when_turned_off(self):
        helper.main(["set-full-charge-off", "off"])
        self.assertEqual(helper.main(["shutdown"]), EXIT_OK)
        self.assertIn("[Long_Life]", self.read(MODE))

    def test_nothing_to_lift_without_a_limit(self):
        helper.main(["set", "battery.charge_mode", "rapid"])
        self.assertEqual(helper.main(["shutdown"]), EXIT_OK)
        self.assertIn("[Fast]", self.read(MODE))
        self.assertEqual(state.load()["lifted"], {})

    def test_a_mode_the_user_sets_replaces_the_lifted_one(self):
        helper.main(["shutdown"])
        helper.main(["set", "battery.charge_mode", "rapid"])
        self.assertEqual(state.load()["lifted"], {})
        helper.main(["restore"])
        self.assertIn("[Fast]", self.read(MODE))

    def test_a_lifted_setting_this_laptop_lacks_waits(self):
        state.lift("battery.charge_end_threshold", "80")
        self.assertEqual(helper.main(["restore"]), EXIT_OK)
        self.assertEqual(state.load()["lifted"], {"battery.charge_end_threshold": "80"})

    def test_usage(self):
        self.assertNotEqual(helper.main(["set-full-charge-off", "maybe"]), EXIT_OK)
        self.assertNotEqual(helper.main(["shutdown", "now"]), EXIT_OK)


class PoweringOff(unittest.TestCase):
    """`systemctl list-jobs --no-legend --plain` during a power off and a reboot."""

    def jobs(self, stdout=None, error=None):
        result = SimpleNamespace(stdout=stdout or "")
        run = mock.patch.object(offcharge, "run", side_effect=error, return_value=result)
        fake = mock.patch.object(offcharge.sysfs, "is_fake", return_value=False)
        with run, fake:
            return offcharge.powering_off()

    def test_power_off(self):
        self.assertTrue(self.jobs("1201 poweroff.target start waiting\n1202 systemd-poweroff.service start waiting\n"))

    def test_reboot(self):
        self.assertFalse(self.jobs("1301 reboot.target start waiting\n1302 systemd-reboot.service start waiting\n"))

    def test_no_jobs_or_no_systemctl(self):
        self.assertFalse(self.jobs(""))
        self.assertFalse(self.jobs(error=CommandError("systemctl: not installed")))


if __name__ == "__main__":
    unittest.main()
