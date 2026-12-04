"""Other tools that change the same settings (roadmap package PK-X02)."""

import os
import subprocess
import unittest
from unittest import mock

from laptux.core import conflicts, doctor, sysfs
from laptux.core.commands import CommandError, DemoStore
from tests.helpers import FakeMachineTest


class Conflicts(FakeMachineTest):
    profile = "generic-only"

    def activate(self, *units):
        for unit in units:
            DemoStore.set(f"service:{unit}", "active")

    def titles(self, **kwargs):
        return {c.title: c for c in conflicts.find(**kwargs)}

    def test_none_on_a_clean_machine(self):
        self.assertEqual(conflicts.find(), [])

    def test_tlp_charge_thresholds(self):
        self.write("/etc/tlp.d/01-battery.conf", "# comment\nSTART_CHARGE_THRESH_BAT0=75\nSTOP_CHARGE_THRESH_BAT0=80\n")
        self.assertEqual(conflicts.find(), [])  # TLP is not running
        self.activate("tlp.service")
        conflict = self.titles()["TLP also controls battery charging"]
        self.assertIn("01-battery.conf: STOP_CHARGE_THRESH_BAT0=80", conflict.detail)
        self.assertIn("battery.charge_end_threshold", conflict.features)

    def test_tlp_and_power_profiles_daemon(self):
        self.activate("tlp.service")
        self.assertNotIn("TLP and power-profiles-daemon are both running", self.titles())
        self.activate("power-profiles-daemon.service")
        self.assertIn("TLP and power-profiles-daemon are both running", self.titles())

    def test_preserve_battery_health(self):
        DemoStore.set("upower:ChargeThresholdEnabled", "true")
        conflict = self.titles()["GNOME “Preserve Battery Health” is on"]
        self.assertEqual(conflict.level, conflicts.INFO)
        self.assertNotIn(conflict.title, self.titles(slow=False))  # the dashboard skips the UPower query

    def test_gnome_battery_extensions(self):
        os.makedirs(self.path(os.path.expanduser(
            "~/.local/share/gnome-shell/extensions/Battery-Health-Charging@maniacx.github.com")))
        conflict = self.titles()["Battery extensions may fight over the same setting"]
        self.assertIn("Battery-Health-Charging@maniacx.github.com", conflict.detail)

    def test_diagnostics_list_them(self):
        self.activate("tlp.service", "power-profiles-daemon.service")
        checks = {c.title: c for c in doctor.run_checks()}
        self.assertEqual(checks["TLP and power-profiles-daemon are both running"].level, doctor.WARN)


class UnitStates(unittest.TestCase):
    def setUp(self):
        sysfs.set_root("/")

    def test_one_systemctl_call(self):
        done = subprocess.CompletedProcess([], 3, stdout="active\ninactive\n", stderr="")
        with mock.patch.object(conflicts, "run", return_value=done) as call:
            states = conflicts.unit_states(("tlp.service", "power-profiles-daemon.service"))
        self.assertEqual(states, {"tlp.service": "active", "power-profiles-daemon.service": "inactive"})
        self.assertEqual(call.call_count, 1)
        self.assertEqual(call.call_args.kwargs["check"], False)  # is-active exits 3 when one unit is inactive

    def test_without_systemctl(self):
        with mock.patch.object(conflicts, "run", side_effect=CommandError("systemctl: not installed")):
            self.assertEqual(conflicts.unit_states(("tlp.service",)), {"tlp.service": "unknown"})


if __name__ == "__main__":
    unittest.main()
