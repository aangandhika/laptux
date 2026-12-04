"""MSI plugin (SPEC.md §11.3, §15): msi-ec of the official kernel and the DKMS driver."""

import contextlib
import io
import json
import os
import shutil
import tarfile
import tempfile
import unittest

from laptux import cli, helper
from laptux.backends.generic.power import PowerProfilesDaemon
from laptux.core import doctor, manifest, plugins, privileged, registry, report, state
from laptux.core.device import device_info
from laptux.core.features import EXPERIMENTAL
from laptux.core.model import END_THRESHOLD, START_THRESHOLD
from laptux.core.privileged import EXIT_INVALID, EXIT_OK, EXIT_UNSUPPORTED, EXIT_USAGE
from laptux.vendors import msi
from laptux.vendors.msi.ec import SETTINGS, ShiftMode
from tests.helpers import FakeMachineTest

EC = "/sys/devices/platform/msi-ec"
EXTRA = {"power.profile", "fan.mode", "fan.boost", "camera.power", "keyboard.fn_win_swap"}


def run(*args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(["--no-color", *args])
    return code, out.getvalue(), err.getvalue()


class Vendor(unittest.TestCase):
    def test_matches_the_dmi_vendors_of_the_kernel_driver(self):
        for name in ("Micro-Star International Co., Ltd.", "MICRO-STAR INTERNATIONAL CO., LTD",
                     "Micro-Star International Co., Ltd"):
            self.assertTrue(msi.VENDOR.matches(name), name)
        self.assertFalse(msi.VENDOR.matches("LENOVO"))
        self.assertIn("msi", [p.VENDOR.id for p in plugins.vendor_plugins()])

    def test_write_manifest_stays_on_the_documented_attributes(self):
        # Never the debug attributes (ec_set, ec_get, ec_dump) or anything outside the platform device.
        for rule in msi.WRITE_MANIFEST:
            for pattern in rule.paths:
                self.assertTrue(pattern.startswith(EC + "/"), pattern)
                self.assertIn(os.path.basename(pattern), SETTINGS, pattern)
                self.assertNotIn("debug", pattern)

    def test_every_backend_is_experimental_and_never_restored(self):
        for backends in msi.BACKENDS.values():
            for backend in backends:
                self.assertEqual(backend.tier, EXPERIMENTAL, backend)
                self.assertFalse(backend.persist, backend)


class Mainline(FakeMachineTest):
    """msi-ec of the official kernel: only the charge thresholds, in power_supply."""

    profile = "msi-mainline"

    def test_only_the_charge_limit(self):
        found = [f.id for f in registry.detect(experimental=True)]
        self.assertEqual(found, [END_THRESHOLD])
        self.assertEqual(registry.resolve(END_THRESHOLD).tier, "stable")

    def test_start_threshold_follows_the_stop_threshold(self):
        # The EC keeps one value (start = stop - 10), so the start threshold is not offered.
        self.assertIsNone(registry.resolve(START_THRESHOLD))
        self.assertEqual(registry.explain(START_THRESHOLD)[0][1], "disabled for this model")
        self.assertIn("10%", registry.resolve(END_THRESHOLD).subtitle)
        code, out, _err = run("threshold", "75-85")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.read("/sys/class/power_supply/BAT1/charge_control_end_threshold"), "85")
        self.assertIn("Stop at 85%", out)

    def test_device(self):
        dev = device_info()
        self.assertEqual(dev.vendor_id, "msi")
        self.assertEqual(dev.display_name, "MSI GF63 Thin 11UC")
        self.assertEqual(dev.machine_type, "MS-16R6")
        self.assertEqual(dev.series, "thin")

    def test_explains_how_to_get_more(self):
        checks = {c.title: c for c in doctor.run_checks()}
        check = checks["msi-ec from the official kernel: charge limits only"]
        self.assertTrue(check.url.endswith("docs/vendors/msi.md"))
        self.assertIn(check.title, [c.title for c in doctor.notices()])

    def test_driver_not_loaded(self):
        shutil.rmtree(self.path("/sys/module/msi_ec"))
        for name in ("charge_control_start_threshold", "charge_control_end_threshold"):
            os.unlink(self.path(f"/sys/class/power_supply/BAT1/{name}"))
        notices = {c.title: c for c in doctor.notices()}
        check = notices["The msi-ec driver is not loaded"]
        self.assertEqual(check.level, doctor.WARN)
        self.assertTrue(check.url.endswith("docs/vendors/msi.md"))


class Dkms(FakeMachineTest):
    """msi-ec DKMS on the Katana GF66 12UE (EC 1583EMS1.111, configuration G2_1)."""

    profile = "msi-dkms"

    def ids(self, experimental):
        return {f.id for f in registry.detect(experimental=experimental)}

    def test_extra_settings_only_with_experimental_features(self):
        stable = self.ids(False)
        self.assertEqual(stable, {END_THRESHOLD, "keyboard.backlight", "power.profile"})
        self.assertIsInstance(registry.resolve("power.profile"), PowerProfilesDaemon)
        everything = self.ids(True)
        self.assertEqual(everything - stable, EXTRA - {"power.profile"})
        self.assertIsInstance(registry.resolve("power.profile", experimental=True), ShiftMode)

    def test_the_process_setting_decides(self):
        self.assertNotIn("fan.boost", self.ids(None))
        registry.set_experimental(True)
        self.assertIn("fan.boost", self.ids(None))
        self.assertIsInstance(registry.resolve("power.profile"), ShiftMode)

    def test_choices_come_from_the_driver(self):
        choices = {f.id: [c.value for c in f.choices()] for f in registry.detect(experimental=True)}
        self.assertEqual(choices["power.profile"], ["eco", "comfort", "turbo"])  # G2_1 has no sport
        self.assertEqual(choices["fan.mode"], ["auto", "silent", "advanced"])  # nor basic
        self.assertEqual(choices["keyboard.fn_win_swap"], ["left", "right"])

    def test_values(self):
        values = {f.id: f.get() for f in registry.detect(experimental=True)}
        self.assertEqual(values["power.profile"], "comfort")
        self.assertEqual(values["fan.mode"], "auto")
        self.assertIs(values["fan.boost"], False)
        self.assertIs(values["camera.power"], True)
        self.assertEqual(values["keyboard.fn_win_swap"], "left")
        self.assertEqual(values["keyboard.backlight"], "2")  # msiacpi::kbd_backlight, levels 0-3

    def test_helper_writes_experimental_settings_when_asked(self):
        for feature_id, value, attr, expected in (
            ("power.profile", "turbo", "shift_mode", "turbo"),
            ("fan.mode", "advanced", "fan_mode", "advanced"),
            ("fan.boost", "on", "cooler_boost", "on"),
            ("camera.power", "off", "webcam", "off"),
            ("keyboard.fn_win_swap", "right", "fn_key", "right"),
        ):
            self.assertEqual(helper.main(["set", "--experimental", feature_id, value]), EXIT_OK, feature_id)
            self.assertEqual(self.read(f"{EC}/{attr}"), expected, feature_id)
        self.assertEqual(state.load()["settings"], {})  # never re-applied at boot

    def test_helper_without_the_option_keeps_to_stable_backends(self):
        self.assertEqual(helper.main(["set", "fan.boost", "on"]), EXIT_UNSUPPORTED)
        # power.profile is power-profiles-daemon then, which the user changes without root.
        self.assertEqual(helper.main(["set", "power.profile", "turbo"]), EXIT_INVALID)
        self.assertEqual(self.read(f"{EC}/shift_mode"), "comfort")
        self.assertEqual(self.read(f"{EC}/cooler_boost"), "off")

    def test_helper_rejects_values_the_driver_does_not_offer(self):
        self.assertEqual(helper.main(["set", "--experimental", "fan.mode", "basic"]), EXIT_INVALID)
        self.assertEqual(helper.main(["set", "--experimental", "power.profile", "sport"]), EXIT_INVALID)
        self.assertEqual(helper.main(["set", "--experimental", "keyboard.fn_win_swap", "middle"]), EXIT_INVALID)
        self.assertEqual(helper.main(["set", "--experimental", "fan.mode", f"{EC}/debug/ec_set"]), EXIT_INVALID)
        self.assertEqual(helper.main(["set", "--experimental"]), EXIT_USAGE)
        self.assertEqual(self.read(f"{EC}/fan_mode"), "auto")

    def test_manifest_guards_every_write(self):
        from laptux.helper.main import _write

        feature = registry.resolve("fan.boost", experimental=True)
        feature.attr = lambda: self.path(f"{EC}/debug/ec_set")  # a backend gone wrong
        with self.assertRaises(manifest.ManifestError):
            _write(feature, True)

    def test_restore_never_writes_experimental_settings(self):
        data = state.load()
        data["settings"] = {"fan.boost": "on", "power.profile": "turbo"}
        state.save(data)
        self.assertEqual(helper.main(["restore"]), EXIT_OK)
        self.assertEqual(self.read(f"{EC}/cooler_boost"), "off")
        self.assertEqual(self.read(f"{EC}/shift_mode"), "comfort")

    def test_callers_pass_their_choice_to_the_helper(self):
        feature = registry.resolve("fan.boost", experimental=True)
        self.assertEqual(privileged.set_command(feature, True)[-3:], ["set", "fan.boost", "on"])
        registry.set_experimental(True)
        self.assertEqual(privileged.set_command(feature, True)[-4:], ["set", "--experimental", "fan.boost", "on"])
        self.assertIn("--experimental", privileged.set_many_command([(feature, False)]))

    def test_unspecified_shift_mode_is_a_state(self):
        self.write(f"{EC}/shift_mode", "unspecified")
        feature = registry.resolve("power.profile", experimental=True)
        self.assertEqual(feature.describe_value(feature.get()), "Not set")
        self.assertNotIn("unspecified", [c.value for c in feature.choices()])

    def test_power_mode_aliases(self):
        feature = registry.resolve("power.profile", experimental=True)
        self.assertEqual(feature.parse("quiet"), "eco")
        self.assertEqual(feature.parse("balanced"), "comfort")
        self.assertEqual(feature.parse("performance"), "turbo")  # no sport on this firmware

    def test_silent_fan_mode_warns(self):
        feature = registry.resolve("fan.mode", experimental=True)
        self.assertIn("off", feature.choices()[1].label)
        self.assertTrue(feature.warning("silent"))
        self.assertFalse(feature.warning("auto"))
        code, out, _err = run("--experimental", "fan", "silent")
        self.assertEqual(code, 0)
        self.assertIn("Watch the temperatures", out)
        self.assertEqual(self.read(f"{EC}/fan_mode"), "silent")

    def test_explain_and_report(self):
        rows = dict(registry.explain("fan.boost"))
        self.assertEqual(rows["msi-ec (DKMS): cooler_boost"], "experimental, turned off")
        data = report.as_dict()
        self.assertFalse(data["experimental_features"])
        self.assertIn("Experimental features: off", report.text())
        registry.set_experimental(True)
        self.assertEqual(dict(registry.explain("fan.boost"))["msi-ec (DKMS): cooler_boost"], "used")

    def test_diagnostics(self):
        checks = {c.title: c for c in doctor.run_checks()}
        self.assertIn("EC firmware 1583EMS1.111", checks)
        self.assertIn("More MSI settings are available", checks)
        self.assertIn("Cooler Boost", checks["More MSI settings are available"].detail)
        notes = [c for c in checks.values() if c.title.startswith("About the MS-1583 board")]
        self.assertTrue(notes and "1583EMS1.111" in notes[0].detail)
        registry.set_experimental(True)
        self.assertIn("The msi-ec DKMS driver is in use", {c.title for c in doctor.run_checks()})

    def test_firmware_the_driver_does_not_support(self):
        # In debug mode the platform device exists even for unknown firmware, without the settings.
        for name in os.listdir(self.path(EC)):
            target = self.path(f"{EC}/{name}")
            shutil.rmtree(target) if os.path.isdir(target) else os.unlink(target)
        self.write(f"{EC}/debug/fw_version", "1583EMS1.999")
        self.assertFalse(self.ids(True) & (EXTRA - {"power.profile"}))
        self.assertIn("msi-ec does not support this EC firmware", {c.title for c in doctor.notices()})

    def test_mcontrolcenter_warning(self):
        self.assertNotIn("MControlCenter is installed", {c.title for c in doctor.run_checks()})
        self.write("/usr/bin/mcontrolcenter", "")
        check = next(c for c in doctor.notices() if c.title == "MControlCenter is installed")
        self.assertEqual(check.level, doctor.WARN)

    def test_device(self):
        dev = device_info()
        self.assertEqual(dev.display_name, "MSI Katana GF66 12UE")
        self.assertEqual(dev.machine_type, "MS-1583")
        self.assertEqual(dev.series, "katana")


class DkmsCli(FakeMachineTest):
    profile = "msi-dkms"

    def test_experimental_setting_needs_the_switch(self):
        code, _out, err = run("set", "fan.boost", "on")
        self.assertEqual(code, 4)
        self.assertIn("--experimental", err)
        self.assertEqual(run("--experimental", "set", "fan.boost", "on")[0], 0)
        self.assertEqual(self.read(f"{EC}/cooler_boost"), "on")

    def test_list_shows_the_tier(self):
        code, out, _err = run("--experimental", "list", "--json")
        self.assertEqual(code, 0)
        tiers = {f["id"]: f["tier"] for f in json.loads(out)}
        self.assertEqual(tiers["fan.boost"], "experimental")
        self.assertEqual(tiers[END_THRESHOLD], "stable")

    def test_preference_from_the_app(self):
        directory = os.path.join(os.environ["XDG_CONFIG_HOME"], "laptux")
        os.makedirs(directory, exist_ok=True)
        with open(os.path.join(directory, "ui.json"), "w", encoding="utf-8") as handle:
            json.dump({"experimental_features": "yes"}, handle)  # not a boolean: ignored
        ids = {f["id"] for f in json.loads(run("status", "--json")[1])["features"]}
        self.assertNotIn("fan.boost", ids)
        with open(os.path.join(directory, "ui.json"), "w", encoding="utf-8") as handle:
            json.dump({"experimental_features": True}, handle)
        ids = {f["id"] for f in json.loads(run("status", "--json")[1])["features"]}
        self.assertIn("fan.boost", ids)


class DkmsCapture(FakeMachineTest):
    profile = "msi-dkms"

    def test_capture_keeps_msi_ec_but_never_the_debug_files(self):
        self.write(f"{EC}/debug/ec_dump", "secret dump")
        out = tempfile.mkdtemp(prefix="laptux-capture-")
        try:
            path = report.capture(out)
            with tarfile.open(path) as archive:
                tree = next(archive.extractfile(m).read().decode() for m in archive.getmembers()
                            if m.name.endswith("tree.toml"))
        finally:
            shutil.rmtree(out, ignore_errors=True)
        self.assertIn(f"{EC}/fw_version", tree)
        self.assertIn(f"{EC}/available_shift_modes", tree)
        self.assertNotIn("ec_dump", tree)
        self.assertIn("/sys/module/msi_ec", tree)


if __name__ == "__main__":
    unittest.main()
