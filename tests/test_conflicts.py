"""Other tools that change the same settings (roadmap package PK-X02)."""

import contextlib
import io
import json
import os
import subprocess
import unittest
from unittest import mock

from laptux import cli
from laptux.core import conflicts, doctor, registry, sysfs
from laptux.core.commands import CommandError, DemoStore
from tests.helpers import FakeMachineTest


class Conflicts(FakeMachineTest):
    profile = "generic-only"

    def activate(self, *units):
        for unit in units:
            DemoStore.set(f"service:{unit}", "active")

    def titles(self, **kwargs):
        detected = {f.id: f for f in registry.detect()}  # power.profile is platform_profile on this laptop
        return {c.title: c for c in conflicts.find(detected, **kwargs)}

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

    def test_tlp_power_mode_without_tlp_pd(self):
        self.activate("tlp.service")
        self.assertIn("tlp-pd", self.titles()["TLP also sets the power mode"].detail)
        self.activate("tlp-pd.service")  # Laptux then switches TLP's profiles over D-Bus
        self.assertNotIn("TLP also sets the power mode", self.titles())

    def test_auto_cpufreq(self):
        self.write("/etc/auto-cpufreq.conf", "[charger]\nplatform_profile = performance\n# platform_profile = quiet\n"
                                             "[battery]\nenable_thresholds = true\nstop_threshold = 80\n")
        self.assertEqual(self.titles(), {})  # not running
        self.activate("auto-cpufreq.service")
        found = self.titles()
        self.assertIn("auto-cpufreq.conf: platform_profile = performance", found["auto-cpufreq also sets the power mode"].detail)
        self.assertNotIn("quiet", found["auto-cpufreq also sets the power mode"].detail)
        self.assertIn("battery.charge_end_threshold", found["auto-cpufreq also controls battery charging"].features)
        self.assertNotIn("auto-cpufreq and power-profiles-daemon are both running", found)
        self.activate("power-profiles-daemon.service")
        self.assertIn("auto-cpufreq and power-profiles-daemon are both running", self.titles())

    def test_tuned(self):
        self.activate("tuned.service")
        self.assertIn("TuneD runs without tuned-ppd", self.titles())
        self.activate("tuned-ppd.service")
        self.assertNotIn("TuneD runs without tuned-ppd", self.titles())

    def test_two_power_profile_services_enabled(self):
        DemoStore.set("enabled:power-profiles-daemon.service", "enabled")
        self.assertNotIn("power-profiles-daemon and tuned-ppd are both enabled", self.titles())
        DemoStore.set("enabled:tuned-ppd.service", "enabled")
        self.assertIn("power-profiles-daemon and tuned-ppd are both enabled", self.titles())

    def test_system76_power_asusd_and_supergfxd(self):
        self.activate("com.system76.PowerDaemon.service", "asusd.service", "supergfxd.service")
        found = self.titles()
        self.assertIn("system76-power also manages power", found)
        self.assertIn("asusctl", found["asusd also manages this laptop"].detail)
        self.assertNotIn("supergfxd also switches the GPU mode", found)  # no GPU mode on this laptop

    def test_no_conflict_with_a_daemon_laptux_goes_through(self):
        self.activate("asusd.service")
        detected = {f.id: f for f in registry.detect()}
        title = "asusd also manages this laptop"
        self.assertEqual(self.titles()[title].features, ("power.profile", "battery.charge_end_threshold"))
        detected["power.profile"].via = "asusd.service"  # as the ASUS plugin's D-Bus backends
        found = {c.title: c for c in conflicts.find(detected)}
        self.assertEqual(found[title].features, ("battery.charge_end_threshold",))
        detected["battery.charge_end_threshold"].via = "asusd.service"
        self.assertNotIn(title, {c.title for c in conflicts.find(detected)})

    def test_gigacenter(self):
        self.assertNotIn("GigaCenter also changes the charge limit and fan mode", self.titles())
        self.activate("gigacenter-daemon.service")
        conflict = self.titles()["GigaCenter also changes the charge limit and fan mode"]
        self.assertEqual(conflict.features, ("battery.charge_end_threshold", "fan.mode"))

    def test_div_acer_manager_max(self):
        for unit in ("damx-daemon.service", "DAMX-Daemon.service"):
            with self.subTest(unit):
                DemoStore.set(f"service:{unit}", "active")
                conflict = self.titles()["Div Acer Manager Max also manages this laptop"]
                self.assertEqual(conflict.features, ("power.profile", "fan.boost", "battery.charge_mode"))
                DemoStore.set(f"service:{unit}", "inactive")
        self.assertNotIn("Div Acer Manager Max also manages this laptop", self.titles())

    def test_every_conflict_names_a_tool_and_features(self):
        self.write("/etc/tlp.conf", "STOP_CHARGE_THRESH_BAT0=80\n")
        self.write("/etc/auto-cpufreq.conf", "platform_profile = performance\nenable_thresholds = true\n")
        DemoStore.set("upower:ChargeThresholdEnabled", "true")
        self.activate(*conflicts.UNITS[:2], "power-profiles-daemon.service", "auto-cpufreq.service", "tuned.service",
                      "com.system76.PowerDaemon.service", "asusd.service")
        found = conflicts.find({f.id: f for f in registry.detect()})
        self.assertGreaterEqual(len(found), 8)
        for conflict in found:
            self.assertTrue(conflict.tool and conflict.features and conflict.detail, conflict)

    def test_diagnostics_list_them(self):
        self.activate("tlp.service", "power-profiles-daemon.service")
        checks = {c.title: c for c in doctor.run_checks()}
        self.assertEqual(checks["TLP and power-profiles-daemon are both running"].level, doctor.WARN)


class Shown(FakeMachineTest):
    """Conflicts on the dashboard (doctor.notices) and in `laptux status`."""

    profile = "generic-only"
    TITLE = "TLP and power-profiles-daemon are both running"

    def setUp(self):
        super().setUp()
        for unit in ("tlp.service", "power-profiles-daemon.service"):
            DemoStore.set(f"service:{unit}", "active")
        DemoStore.set("upower:ChargeThresholdEnabled", "true")

    def status(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(cli.main(["--no-color", "status", *args]), 0)
        return out.getvalue()

    def test_dashboard(self):
        notices = {c.title: c for c in doctor.notices()}
        self.assertTrue(notices[self.TITLE].url.endswith("generic.md#conflicts-with-other-tools"))
        self.assertNotIn("GNOME “Preserve Battery Health” is on", notices)  # information only, and slow

    def test_status_text(self):
        text = self.status()
        self.assertIn("Other tools that change these settings", text)
        self.assertIn("⚠ " + self.TITLE, text)

    def test_status_json(self):
        data = json.loads(self.status("--json"))
        conflict = next(c for c in data["conflicts"] if c["title"] == self.TITLE)
        self.assertEqual((conflict["tool"], conflict["level"], conflict["features"]), ("TLP", "warn", ["power.profile"]))

    def test_nothing_on_a_clean_machine(self):
        DemoStore.set("service:tlp.service", "inactive")
        self.assertNotIn("Other tools that change these settings", self.status())


class GpuModeConflict(FakeMachineTest):
    profile = "ideapad-gaming-3"  # has gpu.mode

    def test_supergfxd(self):
        DemoStore.set("service:supergfxd.service", "active")
        found = {c.title for c in conflicts.find({f.id: f for f in registry.detect()})}
        self.assertIn("supergfxd also switches the GPU mode", found)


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

    def test_is_enabled(self):
        done = subprocess.CompletedProcess([], 1, stdout="enabled\nmasked\n", stderr="")
        with mock.patch.object(conflicts, "run", return_value=done) as call:
            states = conflicts.unit_states(("a.service", "b.service"), "is-enabled")
        self.assertEqual(states, {"a.service": "enabled", "b.service": "masked"})
        self.assertEqual(call.call_args.args[0][:2], ["systemctl", "is-enabled"])

    def test_without_systemctl(self):
        with mock.patch.object(conflicts, "run", side_effect=CommandError("systemctl: not installed")):
            self.assertEqual(conflicts.unit_states(("tlp.service",)), {"tlp.service": "unknown"})


if __name__ == "__main__":
    unittest.main()
