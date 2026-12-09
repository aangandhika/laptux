"""Parity with the audited features (docs/AUDIT.md §5) on the Lenovo fixtures (SPEC.md §23 Phase 3).

For each fixture the tests check which features are found and which backend serves each one, the
Root and Restored columns of the audit, the value read from the fixture and where a write lands.
Writes that need root go through the helper, as they do on a laptop. The command backends (D-Bus,
gsettings, PipeWire, prime-select, envycontrol) are also run outside demo mode, against output in
the format those tools print.
"""

from __future__ import annotations

import contextlib
import io
from typing import NamedTuple
from unittest import mock

from laptux import cli, helper
from laptux.backends.generic import devices, graphics, power
from laptux.cli.main import SHORTCUTS
from laptux.core import registry, state
from laptux.core.commands import DemoStore
from laptux.core.privileged import EXIT_OK, EXIT_UNSUPPORTED
from tests.helpers import FakeMachineTest

VPC = "/sys/bus/platform/devices/VPC2004:00/"
BAT = "/sys/class/power_supply/BAT0/"
BAT1 = "/sys/class/power_supply/BAT1/"
PROFILE = "/sys/firmware/acpi/platform_profile"
LED = "/sys/class/leds/platform::kbd_backlight/brightness"

# The settings of docs/AUDIT.md §5, by their SPEC IDs.
AUDITED = frozenset({
    "battery.charge_mode", "battery.charge_start_threshold", "battery.charge_end_threshold",
    "battery.charge_behaviour", "power.profile", "gpu.mode", "keyboard.fn_lock", "keyboard.backlight",
    "input.touchpad", "usb.always_on", "camera.power", "audio.mic_mute", "fan.mode",
})


class Row(NamedTuple):
    backend: str  # the class that serves the feature
    root: bool  # audit "Root" column: written through the helper
    restored: bool  # audit "Restored" column: saved and re-applied at boot
    value: str  # read from the fixture
    new: str  # written by the test
    file: str | None = None  # where the write lands; None: the demo store stands in for the tool
    content: str | None = None  # the file afterwards, if it differs from `new`


EXPECTED: dict[str, dict[str, Row]] = {
    "ideapad-gaming-3": {
        "battery.charge_mode": Row("ChargeTypes", True, True, "conservation", "rapid",
                                   BAT + "charge_types", "[Fast] Standard Long_Life"),
        "power.profile": Row("PowerProfilesDaemon", False, False, "balanced", "performance"),
        "gpu.mode": Row("PrimeSelect", True, False, "on-demand", "nvidia"),
        "keyboard.fn_lock": Row("FnLock", True, False, "off", "on", VPC + "fn_lock", "1"),
        "keyboard.backlight": Row("KbdBacklightSysfs", True, False, "1", "2", LED),
        "input.touchpad": Row("GnomeTouchpad", False, False, "enabled", "disabled-on-external-mouse"),
        "usb.always_on": Row("AlwaysOnUsb", True, True, "off", "on", VPC + "usb_charging", "1"),
        "audio.mic_mute": Row("MicMute", False, False, "off", "on"),
    },
    # Recorded on the maintainer's laptop (docs/hardware/lenovo.md): unlike the synthetic fixture above it has no
    # keyboard backlight ("Unknown keyboard type") and no usb_charging, and the battery is BAT1. Its fan_mode is
    # hidden: the firmware ignores it (devices.toml).
    "ideapad-gaming-3-real": {
        "battery.charge_mode": Row("ChargeTypes", True, True, "conservation", "rapid",
                                   BAT1 + "charge_types", "[Fast] Standard Long_Life"),
        "power.profile": Row("PowerProfilesDaemon", False, False, "balanced", "performance"),
        "gpu.mode": Row("PrimeSelect", True, False, "on-demand", "nvidia"),
        "keyboard.fn_lock": Row("FnLock", True, False, "off", "on", VPC + "fn_lock", "1"),
        "input.touchpad": Row("GnomeTouchpad", False, False, "enabled", "disabled-on-external-mouse"),
        "audio.mic_mute": Row("MicMute", False, False, "off", "on"),
    },
    "ideapad-legacy": {
        "battery.charge_mode": Row("IdeapadConservationLegacy", True, True, "standard", "conservation",
                                   VPC + "conservation_mode", "1"),
        "power.profile": Row("PlatformProfile", True, False, "low-power", "performance", PROFILE),
        "keyboard.fn_lock": Row("FnLock", True, False, "on", "off", VPC + "fn_lock", "0"),
        "keyboard.backlight": Row("KbdBacklightSysfs", True, False, "0", "1", LED),
        "usb.always_on": Row("AlwaysOnUsb", True, True, "on", "off", VPC + "usb_charging", "0"),
        "camera.power": Row("CameraPower", True, False, "on", "off", VPC + "camera_power", "0"),
        "fan.mode": Row("FanMode", True, False, "1", "4", VPC + "fan_mode"),
    },
    "legion-5": {
        "battery.charge_mode": Row("ChargeTypes", True, True, "standard", "conservation",
                                   BAT + "charge_types", "Fast Standard [Long_Life]"),
        "power.profile": Row("PlatformProfile", True, False, "performance", "max-power", PROFILE),
        "gpu.mode": Row("PrimeSelect", True, False, "hybrid", "integrated"),
        "keyboard.fn_lock": Row("FnLock", True, False, "off", "on", VPC + "fn_lock", "1"),
        "keyboard.backlight": Row("KbdBacklightSysfs", True, False, "2", "0", LED),
        "usb.always_on": Row("AlwaysOnUsb", True, True, "off", "on", VPC + "usb_charging", "1"),
    },
    "thinkpad-t14": {
        "battery.charge_start_threshold": Row("ChargeStartThreshold", True, True, "75", "70",
                                              BAT + "charge_control_start_threshold"),
        "battery.charge_end_threshold": Row("ChargeEndThreshold", True, True, "80", "90",
                                            BAT + "charge_control_end_threshold"),
        "battery.charge_behaviour": Row("ChargeBehaviour", True, False, "auto", "force-discharge",
                                        BAT + "charge_behaviour", "auto inhibit-charge [force-discharge]"),
        "power.profile": Row("PlatformProfile", True, False, "balanced", "low-power", PROFILE),
        "keyboard.backlight": Row("KbdBacklightSysfs", True, False, "0", "2",
                                  "/sys/class/leds/tpacpi::kbd_backlight/brightness"),
    },
}


def run_cli(*args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(["--no-color", *args])
    return code, out.getvalue()


class Parity(FakeMachineTest):
    """One subclass per fixture; `profile` picks the row set in EXPECTED."""

    def expected(self) -> dict[str, Row]:
        return EXPECTED[self.profile]

    def check_features(self):
        found = {f.id: f for f in registry.detect(experimental=True) if f.id in AUDITED}
        self.assertEqual(sorted(found), sorted(self.expected()))
        for feature_id, row in self.expected().items():
            with self.subTest(feature_id):
                feature = found[feature_id]
                self.assertEqual(type(feature).__name__, row.backend)
                self.assertEqual((feature.privileged, feature.persist), (row.root, row.restored))
                self.assertEqual(feature.to_str(feature.get()), row.value)
                self.check_write(feature, row)

    def check_write(self, feature, row):
        new = feature.to_str(feature.parse(row.new))
        if row.root:
            self.assertEqual(helper.main(["set", feature.id, row.new]), EXIT_OK)
        else:
            feature.set(feature.parse(row.new))
        if row.file:
            self.assertEqual(self.read(row.file), row.content if row.content is not None else row.new)
        else:
            self.assertEqual(DemoStore.get(feature.id), new)
        self.assertEqual(feature.to_str(feature.get()), new)
        saved = state.load()["settings"]
        if row.restored:
            self.assertEqual(saved.get(feature.id), new)
        else:
            self.assertNotIn(feature.id, saved)

    def check_cli_shortcuts(self):
        """Each shortcut of the audit prints the value where the feature exists, else "not supported"."""
        for name, (feature_id, _values) in SHORTCUTS.items():
            with self.subTest(shortcut=name):
                code, out = run_cli(name)
                if feature_id in self.expected():
                    self.assertEqual(code, EXIT_OK)
                    self.assertTrue(out.strip())
                else:
                    self.assertEqual(code, EXIT_UNSUPPORTED)


class IdeapadGaming3(Parity):
    profile = "ideapad-gaming-3"

    def test_features(self):
        self.check_features()

    def test_cli_shortcuts(self):
        self.check_cli_shortcuts()

    def test_lenovo_names_for_charge_types(self):
        feature = registry.resolve("battery.charge_mode")
        self.assertEqual(registry.choice_label(feature, "conservation", ""), "Conservation mode")
        self.assertEqual(registry.choice_label(feature, "rapid", ""), "Rapid Charge")


class IdeapadGaming3Recorded(Parity):
    profile = "ideapad-gaming-3-real"

    def test_features(self):
        self.check_features()

    def test_cli_shortcuts(self):
        self.check_cli_shortcuts()

    def test_power_mode_through_power_profiles_daemon(self):
        # The firmware profile comes from lenovo-wmi-gamezone (DYTC is not available on this laptop), with
        # "custom" among its choices; power-profiles-daemon sits on top of it and stays the one Laptux uses.
        self.assertEqual(self.read("/sys/class/platform-profile/platform-profile-0/name"), "lenovo-wmi-gamezone")
        self.assertIn("custom", self.read(PROFILE + "_choices").split())
        self.assertEqual(type(registry.resolve("power.profile")).__name__, "PowerProfilesDaemon")

    def test_fan_mode_hidden_where_the_firmware_ignores_it(self):
        # The kernel offers fan_mode, but on this laptop a written value never reads back (docs/hardware/lenovo.md).
        self.assertEqual(self.read(VPC + "fan_mode"), "0")
        self.assertIsNone(registry.resolve("fan.mode"))
        self.assertTrue(registry.disabled("fan.mode"))


class IdeapadLegacy(Parity):
    profile = "ideapad-legacy"

    def test_features(self):
        self.check_features()

    def test_cli_shortcuts(self):
        self.check_cli_shortcuts()

    def test_lenovo_name_for_the_legacy_interface(self):
        feature = registry.resolve("battery.charge_mode")
        self.assertEqual(registry.choice_label(feature, "conservation", ""), "Conservation mode")

    def test_touchpad_in_the_embedded_controller(self):
        # ideapad_laptop adds VPC2004:*/touchpad on models whose EC switches the touchpad.
        self.write(VPC + "touchpad", "1")
        feature = registry.resolve("input.touchpad")
        self.assertEqual(type(feature).__name__, "TouchpadEC")
        self.assertEqual((feature.privileged, feature.persist), (True, False))
        self.assertTrue(feature.get())
        self.assertEqual(helper.main(["set", "input.touchpad", "off"]), EXIT_OK)
        self.assertEqual(self.read(VPC + "touchpad"), "0")

    def test_fan_mode_reported_as_133(self):
        self.write(VPC + "fan_mode", "133")  # some firmware reports super silent like this
        self.assertEqual(registry.resolve("fan.mode").get(), "0")


class Legion5(Parity):
    profile = "legion-5"

    def test_features(self):
        self.check_features()

    def test_cli_shortcuts(self):
        self.check_cli_shortcuts()

    def test_legacy_switch_steps_aside_for_charge_types(self):
        # conservation_mode is still there, but charge_types is the interface to use.
        self.assertTrue(self.read(VPC + "conservation_mode"))
        self.assertEqual(type(registry.resolve("battery.charge_mode")).__name__, "ChargeTypes")


class ThinkPadT14(Parity):
    profile = "thinkpad-t14"

    def test_features(self):
        self.check_features()

    def test_cli_shortcuts(self):
        self.check_cli_shortcuts()


class FakeTools:
    """Stands in for `commands.output`, `run` and `which` with answers per command line."""

    def __init__(self, answers: dict[tuple[str, ...], str]):
        self.answers = answers
        self.ran: list[list[str]] = []

    def output(self, argv, timeout=10.0):
        return self.answers.get(tuple(argv))

    def run(self, argv, timeout=10.0, check=True):
        self.ran.append(list(argv))

    def which(self, name):
        return f"/usr/bin/{name}" if any(key[0] == name for key in self.answers) else None


PPD = ("org.freedesktop.UPower.PowerProfiles", "/org/freedesktop/UPower/PowerProfiles",
       "org.freedesktop.UPower.PowerProfiles")
KBD = ("org.freedesktop.UPower", "/org/freedesktop/UPower/KbdBacklight", "org.freedesktop.UPower.KbdBacklight")
TOUCHPAD = ("org.gnome.desktop.peripherals.touchpad", "send-events")

DESKTOP = {
    ("busctl", "--system", "get-property", *PPD, "ActiveProfile"): 's "balanced"',
    ("busctl", "--system", "get-property", *PPD, "Profiles"):
        'aa{sv} 3 2 "Profile" s "power-saver" "Driver" s "platform_profile" '
        '2 "Profile" s "balanced" "Driver" s "platform_profile" '
        '2 "Profile" s "performance" "Driver" s "platform_profile"',
    ("busctl", "--system", "call", *KBD, "GetMaxBrightness"): "i 2",
    ("busctl", "--system", "call", *KBD, "GetBrightness"): "i 1",
    ("gsettings", "range", *TOUCHPAD): "enum\n'enabled'\n'disabled'\n'disabled-on-external-mouse'",
    ("gsettings", "get", *TOUCHPAD): "'disabled-on-external-mouse'",
    ("wpctl", "get-volume", "@DEFAULT_AUDIO_SOURCE@"): "Volume: 0.40 [MUTED]",
    ("prime-select", "query"): "on-demand",
}


class ToolOutput(FakeMachineTest):
    """Command backends outside demo mode, on a laptop with platform_profile and a keyboard LED."""

    profile = "ideapad-legacy"

    def use(self, answers):
        self.tools = FakeTools(answers)
        patches = [mock.patch("laptux.core.sysfs.is_fake", return_value=False)]
        for module in (devices, graphics, power):
            for name in ("output", "run", "which"):
                if hasattr(module, name):
                    patches.append(mock.patch.object(module, name, getattr(self.tools, name)))
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)

    def test_user_level_services_come_first(self):
        self.use(DESKTOP)
        chosen = {fid: type(registry.resolve(fid)).__name__
                  for fid in ("power.profile", "keyboard.backlight", "input.touchpad", "audio.mic_mute", "gpu.mode")}
        self.assertEqual(chosen, {"power.profile": "PowerProfilesDaemon", "keyboard.backlight": "KbdBacklightUPower",
                                  "input.touchpad": "GnomeTouchpad", "audio.mic_mute": "MicMute",
                                  "gpu.mode": "PrimeSelect"})

    def test_power_profiles_daemon(self):
        self.use(DESKTOP)
        feature = power.PowerProfilesDaemon()
        self.assertEqual(feature.get(), "balanced")
        self.assertEqual([c.value for c in feature.choices()], ["power-saver", "balanced", "performance"])
        self.assertEqual(feature.parse("quiet"), "power-saver")
        feature.set("performance")
        self.assertEqual(self.tools.ran, [["busctl", "--system", "set-property", *PPD, "ActiveProfile", "s",
                                           "performance"]])

    def test_upower_keyboard_backlight(self):
        self.use(DESKTOP)
        feature = devices.KbdBacklightUPower()
        self.assertEqual(feature.get(), "1")
        self.assertEqual([c.label for c in feature.choices()], ["Off", "Low", "High"])
        feature.set(feature.parse("high"))
        self.assertEqual(self.tools.ran, [["busctl", "--system", "call", *KBD, "SetBrightness", "i", "2"]])

    def test_gnome_touchpad(self):
        self.use(DESKTOP)
        feature = devices.GnomeTouchpad()
        self.assertEqual(feature.get(), "disabled-on-external-mouse")
        feature.set(feature.parse("on"))
        self.assertEqual(self.tools.ran, [["gsettings", "set", *TOUCHPAD, "enabled"]])

    def test_microphone_with_pipewire_then_pulseaudio(self):
        self.use(DESKTOP)
        feature = devices.MicMute()
        self.assertIs(feature.get(), True)
        feature.set(False)
        self.assertEqual(self.tools.ran, [["wpctl", "set-mute", "@DEFAULT_AUDIO_SOURCE@", "0"]])
        self.use({("pactl", "get-source-mute", "@DEFAULT_SOURCE@"): "Mute: no"})
        self.assertIs(feature.get(), False)
        feature.set(True)
        self.assertEqual(self.tools.ran, [["pactl", "set-source-mute", "@DEFAULT_SOURCE@", "1"]])

    def test_gpu_mode_with_prime_select_then_envycontrol(self):
        self.use(DESKTOP)
        feature = graphics.PrimeSelect()
        self.assertEqual(feature.get(), "on-demand")
        feature.set(feature.parse("dgpu"))
        self.assertEqual(self.tools.ran, [["prime-select", "nvidia"]])
        self.use({("envycontrol", "--query"): "Current graphics mode is: hybrid"})
        feature = registry.resolve("gpu.mode")
        self.assertEqual(type(feature).__name__, "EnvyControl")
        self.assertEqual(feature.get(), "hybrid")
        feature.set(feature.parse("integrated"))
        self.assertEqual(self.tools.ran, [["envycontrol", "-s", "integrated"]])

    def test_without_desktop_services_root_backends_take_over(self):
        self.use({})
        chosen = {fid: type(registry.resolve(fid)).__name__ for fid in ("power.profile", "keyboard.backlight")}
        self.assertEqual(chosen, {"power.profile": "PlatformProfile", "keyboard.backlight": "KbdBacklightSysfs"})
        for fid in ("input.touchpad", "audio.mic_mute", "gpu.mode"):
            self.assertIsNone(registry.resolve(fid))
