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
        with mock.patch.dict(os.environ, env), mock.patch.object(hardware_test.Test, "laptux", in_process), \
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
                            "usb.always_on", "battery.charge_end_threshold", "fan.mode", "fan.boost",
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

    def test_hint_when_the_password_is_not_typed_in_time(self):
        test = hardware_test.Test.__new__(hardware_test.Test)
        test.lang, test.privileged = "en", {"keyboard.fn_lock"}
        timed_out = Result(124, "", "laptux: timed out")
        out = io.StringIO()
        with mock.patch.object(hardware_test.Test, "laptux", return_value=timed_out), contextlib.redirect_stdout(out):
            self.assertIs(test.set_value("keyboard.fn_lock", "on"), timed_out)
        self.assertIn("Password window for keyboard.fn_lock = on", out.getvalue())
        self.assertIn("No password in 5 minutes", out.getvalue())
