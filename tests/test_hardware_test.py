"""tools/hardware_test.py: the hardware test kit, run on recorded laptops with the CLI called in-process."""

import contextlib
import glob
import io
import os
import tarfile
import tempfile
from unittest import mock

from laptux import cli
from laptux.core import state
from tests.helpers import FakeMachineTest
from tools import hardware_test
from tools.hardware_test import FAIL, Result


def in_process(_test, *args, experimental=False):
    """The laptux command, run in this process (a real process per call is slow on a mounted drive)."""
    argv = (["--experimental"] if experimental else []) + list(args)
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = cli.main(argv)
        except SystemExit as exc:
            code = exc.code if isinstance(exc.code, int) else 2
    return Result(code, out.getvalue(), err.getvalue())


class KitTest(FakeMachineTest):
    def run_kit(self, *args):
        out = tempfile.mkdtemp(dir=self.root)
        values = self.values()
        env = {"LAPTUX_SYSFS_ROOT": self.root, "LAPTUX_CLI": "laptux"}
        self.output = io.StringIO()
        self.calls = []

        def laptux(test, *argv, experimental=False):
            self.calls.append(argv)
            return in_process(test, *argv, experimental=experimental)

        with mock.patch.dict(os.environ, env), mock.patch.object(hardware_test.Test, "laptux", laptux), \
                contextlib.redirect_stdout(self.output):
            code = hardware_test.main(["--assume-yes", "--out", out, *args])
        self.assertEqual(code, 0)
        folder = next(p for p in glob.glob(os.path.join(out, "laptux-test-*")) if os.path.isdir(p))
        with open(os.path.join(folder, "checks.md"), encoding="utf-8") as handle:
            checks = handle.read()
        self.assertEqual(self.values(), values, "every setting is put back")
        return folder, checks

    def values(self):
        return {fid: in_process(None, "get", fid, experimental=True).out.strip()
                for fid in ("battery.charge_mode", "power.profile", "keyboard.backlight", "keyboard.fn_lock",
                            "usb.always_on", "battery.charge_start_threshold", "battery.charge_end_threshold",
                            "fan.mode", "fan.boost",
                            "camera.power", "keyboard.fn_win_swap")}

    def assert_nothing_secret(self, folder):
        archive = folder + ".tar.gz"
        self.assertTrue(os.path.isfile(archive))
        with tarfile.open(archive) as tar:
            names = tar.getnames()
            texts = [tar.extractfile(m).read().decode("utf-8", "replace") for m in tar.getmembers() if m.isfile()
                     and not m.name.endswith(".tar.gz")]
        for name in ("system.txt", "battery.txt", "hwmon.txt", "checks.md", "summary.md", "laptux-report.json"):
            self.assertTrue(any(n.endswith("/" + name) for n in names), name)
        for text in texts:
            for word in ("product_serial", "board_serial", "product_uuid", "serial_number"):
                self.assertNotIn(word, text)
            self.assertIsNone(hardware_test.MAC.search(text))
            self.assertIsNone(hardware_test.UUID.search(text))


class IdeaPad(KitTest):
    profile = "ideapad-gaming-3"

    def test_every_check_passes_and_settings_come_back(self):
        folder, checks = self.run_kit("--no-questions")
        self.assertNotIn(f"{FAIL.upper()} ", checks)
        for line in ("laptux set battery.charge_mode rapid", "laptux rapid off keeps Conservation mode",
                     "laptux set keyboard.fn_lock on", "laptux set power.profile performance",
                     "a wrong value exits with 3", "exits with 4", "laptux report --capture",
                     "the note about the missing MUX switch"):
            self.assertIn(line, checks)
        self.assert_nothing_secret(folder)
        with open(os.path.join(folder, "summary.md"), encoding="utf-8") as handle:
            summary = handle.read()
        self.assertIn("IdeaPad Gaming 3 15ACH6", summary)
        self.assertIn("0 failed", summary)

    def test_says_when_a_password_window_opens(self):
        self.run_kit("--no-questions")
        output = self.output.getvalue()
        self.assertIn("Password window for keyboard.fn_lock = on", output)
        self.assertNotIn("Password window for power.profile", output)  # power-profiles-daemon asks for none

    def test_questions_in_indonesian(self):
        _folder, checks = self.run_kit("--lang", "id")
        self.assertIn("Conservation mode nyala dengan charger tercolok", checks)
        self.assertIn("Tekan Fn+Esc", checks)
        self.assertIn("Hotkey lampu keyboard", checks)
        self.assertIn("Always-on USB nyala", checks)
        self.assertNotIn("msi-ec", checks)

    def test_collect_only_changes_nothing(self):
        with mock.patch.object(hardware_test.Test, "try_value") as try_value:
            _folder, checks = self.run_kit("--collect-only")
        try_value.assert_not_called()
        self.assertNotIn("laptux set", checks)

    def test_after_reboot_compares_the_saved_settings(self):
        state.remember("battery.charge_mode", "conservation")
        state.remember("keyboard.fn_lock", "on")  # not what the laptop has now
        _folder, checks = self.run_kit("--after-reboot")
        self.assertIn("- [x] battery.charge_mode = conservation", checks)
        self.assertIn("FAIL keyboard.fn_lock = on — now 'off'", checks)


class IdeaPadRecorded(KitTest):
    """The capture from the maintainer's laptop: no keyboard backlight, no Always-on USB, and a fan_mode its firmware
    ignores, which Laptux hides."""

    profile = "ideapad-gaming-3-real"

    def test_every_check_passes_and_settings_come_back(self):
        folder, checks = self.run_kit("--no-questions")
        self.assertNotIn(f"{FAIL.upper()} ", checks)
        for line in ("laptux set battery.charge_mode rapid", "laptux set keyboard.fn_lock on",
                     "the note about the missing MUX switch"):
            self.assertIn(line, checks)
        self.assertNotIn("fan.mode", checks)
        self.assertNotIn("usb.always_on", checks)
        self.assert_nothing_secret(folder)

    def test_no_questions_about_settings_it_does_not_have(self):
        _folder, checks = self.run_kit("--lang", "id")
        self.assertNotIn("Hotkey lampu keyboard", checks)
        self.assertNotIn("Always-on USB", checks)
        self.assertNotIn("Fan mode di aplikasi", checks)


class IdeaPadWithFanMode(KitTest):
    profile = "ideapad-legacy"

    def test_fan_modes_tried_and_put_back(self):
        _folder, checks = self.run_kit("--no-questions")
        self.assertIn("laptux set fan.mode 0", checks)
        self.assertIn("laptux set fan.mode 4", checks)
        self.assertNotIn("laptux set fan.mode 2", checks)  # Dust cleaning runs a cleaning cycle
        self.assertNotIn(f"{FAIL.upper()} laptux set fan.mode", checks)
        self.assertEqual(self.read("/sys/bus/platform/devices/VPC2004:00/fan_mode"), "1")

    def test_asks_about_the_fan_modes(self):
        _folder, checks = self.run_kit("--lang", "id")
        self.assertIn("Fan mode di aplikasi", checks)


class KatanaWithDkms(KitTest):
    profile = "msi-dkms"

    def test_msi_checks(self):
        folder, checks = self.run_kit("--no-questions")
        for line in ("EC firmware 1583EMS1.111 in Diagnostics", "laptux set battery.charge_end_threshold 60",
                     "experimental settings need --experimental", "laptux set power.profile turbo",
                     "laptux set fan.mode silent", "Fan mode Silent", "laptux set fan.boost on",
                     "laptux set keyboard.fn_win_swap right"):
            self.assertIn(line, checks)
        failed = [line for line in checks.splitlines() if " FAIL " in line]
        # The recorded tree does not move the start threshold as the msi-ec driver does (stop - 10).
        self.assertTrue(all("start threshold follows" in line for line in failed), failed)
        self.assertEqual(self.read("/sys/devices/platform/msi-ec/fan_mode"), "auto")
        self.assert_nothing_secret(folder)


class AsusVivobook(KitTest):
    """No vendor checks for ASUS, but the charge limit is tried on every brand."""

    profile = "vivobook"

    def test_charge_limit_tried_and_put_back(self):
        folder, checks = self.run_kit("--no-questions")
        self.assertNotIn(f"{FAIL.upper()} ", checks)
        for value in ("60", "80", "100"):
            self.assertIn(f"laptux set battery.charge_end_threshold {value}", checks)
        self.assertNotIn("laptux threshold", checks)
        self.assert_nothing_secret(folder)


class ThinkPad(KitTest):
    """A start and a stop threshold: the kernel refuses a stop at or below the start, so both move together."""

    profile = "thinkpad-t14"

    def test_both_thresholds_move_together_and_come_back(self):
        _folder, checks = self.run_kit("--no-questions")
        self.assertNotIn(f"{FAIL.upper()} ", checks)
        for pair in ("50-60", "70-80", "90-100"):
            self.assertIn(f"laptux threshold {pair}", checks)
        alone = [call for call in self.calls if call[:1] == ("set",)
                 and call[1] in ("battery.charge_start_threshold", "battery.charge_end_threshold")]
        self.assertEqual(alone, [], "one threshold written alone can be refused by the kernel")


class KatanaWithoutDriver(KitTest):
    profile = "msi-dkms"

    def test_the_missing_driver(self):
        import shutil

        shutil.rmtree(self.path("/sys/devices/platform/msi-ec"))
        shutil.rmtree(self.path("/sys/module/msi_ec"), ignore_errors=True)
        _folder, checks = self.run_kit("--no-questions")
        self.assertIn("msi-ec is not loaded", checks)
        self.assertIn("- [x] Laptux says the driver is missing", checks)
        self.assertNotIn("fan.mode", checks)


class Helpers(FakeMachineTest):
    def test_scrub_and_secret_names(self):
        self.assertEqual(hardware_test.scrub("wlan 00:11:22:33:44:55 id 123e4567-e89b-12d3-a456-426614174000"),
                         "wlan <mac removed> id <uuid removed>")
        for name in ("serial_number", "product_uuid", "uevent", "address", "modalias"):
            self.assertTrue(hardware_test.SECRET.search(name), name)
        self.assertFalse(hardware_test.SECRET.search("charge_control_end_threshold"))

    def test_typed_answers_lose_escape_sequences(self):
        # An arrow key where the line can't be edited arrives as ESC [ D (found in a real report).
        self.assertEqual(hardware_test.plain('tetap "\x1b[D\x1b[Ddipakai'), 'tetap "dipakai')
        self.assertEqual(hardware_test.plain("word\x1b[1;5Cnext\x7f"), "wordnext")
        self.assertEqual(hardware_test.plain("tab\tand text"), "tab\tand text")

    def test_kernel_log_keeps_the_headline_of_a_warning(self):
        # The IdeaPad run kept only "Modules linked in: ... lenovo_wmi_other ..." of a warning at boot.
        log = "\n".join([
            "[    6.195900] ------------[ cut here ]------------",
            "[    6.195910] WARNING: CPU: 3 PID: 412 at drivers/gpu/example.c:120 example_init+0x1c/0x40 [example]",
            "[    6.195953] Modules linked in: btrtl lenovo_wmi_other nvidia(O)",
            "[    6.196084] Hardware name: LENOVO 82K2/LNVNB161216, BIOS H3CN32WW(V2.02) 02/23/2022",
            "[    6.196090] RIP: 0010:example_init+0x1c/0x40 [example]",
            "[    6.196100] Call Trace:",
            "[    6.196200] ---[ end trace 0000000000000000 ]---",
            "[    7.000000] usb 1-1: new high-speed USB device number 2 using xhci_hcd",
        ])
        test = hardware_test.Test.__new__(hardware_test.Test)
        test.root, test.lang = "", "en"
        with mock.patch.object(hardware_test.Test, "run", return_value=Result(0, log, "")):
            kept = test.kernel_log().splitlines()
        self.assertEqual(kept, log.splitlines()[:-1])

    def test_opens_the_app_for_the_questions(self):
        test = hardware_test.Test.__new__(hardware_test.Test)
        test.root, test.lang = "", "en"
        out = io.StringIO()
        with mock.patch.object(hardware_test.shutil, "which", return_value="/usr/bin/laptux-gui"), \
                mock.patch.object(hardware_test.subprocess, "Popen") as popen, contextlib.redirect_stdout(out):
            test.open_app()
        popen.assert_called_once()
        self.assertEqual(popen.call_args.args[0], ["/usr/bin/laptux-gui"])
        self.assertTrue(popen.call_args.kwargs["start_new_session"])  # it stays open after the kit ends
        self.assertIn("Laptux opens now", out.getvalue())

    def test_says_how_to_open_the_app_when_it_cannot(self):
        test = hardware_test.Test.__new__(hardware_test.Test)
        test.root, test.lang = "", "id"
        out = io.StringIO()
        with mock.patch.object(hardware_test.shutil, "which", return_value="/usr/bin/laptux-gui"), \
                mock.patch.object(hardware_test.subprocess, "Popen", side_effect=OSError("no display")), \
                contextlib.redirect_stdout(out):
            test.open_app()
        self.assertIn("Buka Laptux dari daftar aplikasi", out.getvalue())

    def test_no_app_started_on_a_recorded_laptop(self):
        test = hardware_test.Test.__new__(hardware_test.Test)
        test.root, test.lang = self.root, "en"
        out = io.StringIO()
        with mock.patch.object(hardware_test.subprocess, "Popen") as popen, contextlib.redirect_stdout(out):
            test.open_app()
        popen.assert_not_called()
        self.assertIn("Open Laptux from the app grid", out.getvalue())

    def test_hint_when_the_password_is_not_typed_in_time(self):
        test = hardware_test.Test.__new__(hardware_test.Test)
        test.lang, test.privileged = "en", {"keyboard.fn_lock"}
        timed_out = Result(124, "", "laptux: timed out")
        out = io.StringIO()
        with mock.patch.object(hardware_test.Test, "laptux", return_value=timed_out), contextlib.redirect_stdout(out):
            self.assertIs(test.set_value("keyboard.fn_lock", "on"), timed_out)
        self.assertIn("Password window for keyboard.fn_lock = on", out.getvalue())
        self.assertIn("No password in 5 minutes", out.getvalue())
