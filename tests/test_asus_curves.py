"""ASUS fan curves (PK-X04): asus-wmi through the helper without asusd, asusd's D-Bus interface with it."""

import json
from types import SimpleNamespace
from unittest import mock

from laptux import helper
from laptux.core import conflicts, curves, manifest, privileged, registry, state, sysfs
from laptux.core.commands import CommandError, DemoStore
from laptux.core.curves import FIRMWARE
from laptux.core.privileged import EXIT_INVALID, EXIT_OK
from laptux.vendors.asus import fancurves
from laptux.vendors.asus.fancurves import (
    AsusdCpuFanCurve,
    AsusdGpuFanCurve,
    CpuFanCurve,
    GpuFanCurve,
)
from tests.helpers import FakeMachineTest

GOOD = "30:0,40:10,50:20,60:35,70:50,80:70,90:90,100:100"
NODE = "/sys/devices/platform/asus-nb-wmi/hwmon/hwmon6"
FAN_CURVE_DATA = "dbus:xyz.ljones.Asusd:FanCurveData"
#: The factory points of the fixtures' CPU fan, in percent (asus-wmi shows them as 255 × percent / 100).
FACTORY_CPU = ((39, 0), (49, 0), (59, 10), (69, 20), (79, 30), (89, 45), (99, 60), (109, 75))


class WithoutAsusd(FakeMachineTest):
    """TUF Gaming A15 without asusd: the curves are written by the helper into asus_custom_fan_curve."""

    profile = "tuf-gaming-a15"

    def test_backends(self):
        cpu, gpu = registry.resolve("fan.cpu_curve"), registry.resolve("fan.gpu_curve")
        self.assertIsInstance(cpu, CpuFanCurve)
        self.assertIsInstance(gpu, GpuFanCurve)
        self.assertIsNone(registry.resolve("fan.mid_curve"))  # two fans on this model
        self.assertEqual((cpu.privileged, cpu.persist, cpu.tier, cpu.curve_size()), (True, True, "stable", 8))
        self.assertEqual(cpu.get(), FIRMWARE)
        self.assertEqual(cpu.points(), FACTORY_CPU)
        self.assertEqual(cpu.describe_value(cpu.get()), "Firmware curve")

    def test_the_helper_writes_a_curve(self):
        self.assertEqual(helper.main(["set", "fan.cpu_curve", GOOD]), EXIT_OK)
        self.assertEqual(self.read(NODE + "/pwm1_enable"), "1")
        self.assertEqual(self.read(NODE + "/pwm1_auto_point4_temp"), "60")
        self.assertEqual(self.read(NODE + "/pwm1_auto_point4_pwm"), "90")  # 35 % -> 89.25, rounded up
        self.assertEqual(self.read(NODE + "/pwm2_enable"), "2")  # the GPU fan is untouched
        feature = registry.resolve("fan.cpu_curve")
        self.assertEqual(curves.to_str(feature.get()), GOOD)
        self.assertEqual(state.load()["settings"], {"fan.cpu_curve": GOOD})
        self.assertEqual(helper.main(["set", "fan.cpu_curve", "firmware"]), EXIT_OK)
        self.assertEqual(self.read(NODE + "/pwm1_enable"), "2")
        self.assertEqual(feature.get(), FIRMWARE)

    def test_the_helper_refuses_bad_curves(self):
        for value in ("30:0,40:0,50:0,60:0,70:0,80:0,90:0,100:0",  # fans off when hot
                      "30:0,40:10,50:5,60:35,70:50,80:70,90:90,100:100",  # a speed goes down
                      "30:0,90:100",  # two points
                      "30:0,40:10,50:20,60:35,70:50,80:70,90:90,130:100"):  # 130 °C
            with self.subTest(value=value):
                self.assertEqual(helper.main(["set", "fan.cpu_curve", value]), EXIT_INVALID)
        self.assertEqual(self.read(NODE + "/pwm1_enable"), "2")
        self.assertEqual(self.read(NODE + "/pwm1_auto_point1_temp"), "39")
        self.assertEqual(state.load()["settings"], {})

    def test_manifest_keeps_each_fan_to_its_files(self):
        check = manifest.path_guard("fan.cpu_curve")
        root = sysfs.current()
        check(root, self.path(NODE + "/pwm1_auto_point8_temp"))
        check(root, self.path(NODE + "/pwm1_enable"))
        for name in ("pwm2_enable", "pwm1_auto_point9_temp", "pwm1", "fan1_input"):
            with self.subTest(name=name), self.assertRaises(manifest.ManifestError):
                check(root, self.path(NODE + "/" + name))

    def test_restore_writes_the_curve(self):
        # The power mode is not restored by Laptux (the firmware or power-profiles-daemon keeps it, and the
        # restore unit runs after power-profiles-daemon); the curve is written on top of it, enable last.
        state.remember("fan.cpu_curve", GOOD)
        written = []
        original = sysfs.write

        def record(path, value):
            written.append(path)
            return original(path, value)

        with mock.patch.object(sysfs, "write", side_effect=record):
            self.assertEqual(helper.main(["restore"]), EXIT_OK)
        names = [path.rsplit("/", 1)[-1] for path in written]
        self.assertEqual(names[0], "pwm1_auto_point1_pwm")
        self.assertEqual(names[-1], "pwm1_enable")
        self.assertEqual(self.read(NODE + "/pwm1_enable"), "1")
        # After a resume the driver may still say "custom" while the firmware dropped it: written again.
        written.clear()
        with mock.patch.object(sysfs, "write", side_effect=record):
            self.assertEqual(helper.main(["restore"]), EXIT_OK)
        self.assertIn("pwm1_enable", [path.rsplit("/", 1)[-1] for path in written])

    def test_a_remembered_firmware_curve_is_not_written_at_boot(self):
        state.remember("fan.cpu_curve", "firmware")
        with mock.patch.object(sysfs, "write") as write:
            self.assertEqual(helper.main(["restore"]), EXIT_OK)
        write.assert_not_called()

    def test_the_helper_writes_the_curve_again_after_a_power_mode(self):
        self.assertEqual(helper.main(["set", "fan.cpu_curve", GOOD]), EXIT_OK)
        self.write(NODE + "/pwm1_enable", "2")  # what asus-wmi does when the power mode changes
        self.assertEqual(helper.main(["set", "power.profile", "quiet"]), EXIT_OK)
        self.assertEqual(self.read("/sys/firmware/acpi/platform_profile"), "quiet")
        self.assertEqual(self.read(NODE + "/pwm1_enable"), "1")
        state.set_restore(False)  # the user turned re-applying off
        self.write(NODE + "/pwm1_enable", "2")
        self.assertEqual(helper.main(["set", "power.profile", "balanced"]), EXIT_OK)
        self.assertEqual(self.read(NODE + "/pwm1_enable"), "2")

    def test_the_app_writes_the_curve_again_after_its_own_power_mode_change(self):
        cpu = registry.resolve("fan.cpu_curve")
        privileged.apply_many([(cpu, cpu.parse(GOOD))])  # demo mode: in-process, remembered like the helper
        self.assertEqual(state.load()["settings"]["fan.cpu_curve"], GOOD)
        self.write(NODE + "/pwm1_enable", "2")
        profile = registry.resolve("power.profile")
        privileged.apply_many([(profile, "performance")])
        self.assertEqual(self.read(NODE + "/pwm1_enable"), "1")
        # A curve that is part of the same change is written once, as given.
        privileged.apply_many([(profile, "quiet"), (cpu, FIRMWARE)])
        self.assertEqual(self.read(NODE + "/pwm1_enable"), "2")


class ThroughAsusd(FakeMachineTest):
    """ROG Zephyrus G14 with asusd: the curves of the current power mode, changed through D-Bus as the user."""

    profile = "rog-zephyrus-g14"

    def test_backends(self):
        cpu, gpu = registry.resolve("fan.cpu_curve"), registry.resolve("fan.gpu_curve")
        self.assertIsInstance(cpu, AsusdCpuFanCurve)
        self.assertIsInstance(gpu, AsusdGpuFanCurve)
        self.assertIsNone(registry.resolve("fan.mid_curve"))
        self.assertEqual((cpu.privileged, cpu.persist, cpu.via), (False, False, "asusd.service"))
        self.assertEqual(cpu.get(), FIRMWARE)

    def test_curves_per_power_mode(self):
        cpu = registry.resolve("fan.cpu_curve")
        privileged.apply_many([(cpu, cpu.parse(GOOD))])
        self.assertEqual(curves.to_str(cpu.get()), GOOD)
        self.assertEqual(self.read(NODE + "/pwm1_enable"), "2")  # asusd writes the node, not Laptux
        self.assertEqual(state.load()["settings"], {})
        stored = json.loads(DemoStore.get(FAN_CURVE_DATA + " u 0"))
        self.assertEqual(stored["type"], "a(sayayb)")
        self.assertEqual(stored["data"][0][0][1][3], 90)  # 35 % as asusd's 0–255
        self.assertEqual(stored["data"][0][0][3], True)
        self.assertEqual(stored["data"][0][1][3], False)  # the GPU curve stays as it was
        DemoStore.set("dbus:xyz.ljones.Asusd:PlatformProfile", "u 2")  # quiet: its own curves
        self.assertEqual(cpu.get(), FIRMWARE)
        DemoStore.set("dbus:xyz.ljones.Asusd:PlatformProfile", "u 0")
        privileged.apply_many([(cpu, FIRMWARE)])
        stored = json.loads(DemoStore.get(FAN_CURVE_DATA + " u 0"))
        self.assertEqual((stored["data"][0][0][3], stored["data"][0][0][2][0]), (False, 30))  # points kept
        self.assertEqual(cpu.get(), FIRMWARE)

    def test_the_helper_refuses_them(self):
        self.assertEqual(helper.main(["set", "fan.cpu_curve", GOOD]), EXIT_INVALID)
        self.assertEqual(self.read(NODE + "/pwm1_enable"), "2")

    def test_no_conflict_with_asusd(self):
        found = conflicts.find({f.id: f for f in registry.detect()})
        self.assertFalse([c for c in found if "fan.cpu_curve" in c.features])

    def test_answers_busctl_may_give(self):
        cpu = registry.resolve("fan.cpu_curve")
        # The fan as a number and the curves without the outer list.
        DemoStore.set(FAN_CURVE_DATA, json.dumps({"type": "a(uayayb)", "data": [
            [0, [0, 0, 25, 51, 76, 114, 153, 191], [39, 49, 59, 69, 79, 89, 99, 109], True]]}))
        self.assertEqual(cpu.get().points, FACTORY_CPU)
        # Another shape of CurveData: not asusd as Laptux knows it.
        DemoStore.set(FAN_CURVE_DATA, json.dumps({"type": "a(sayayayb)", "data": [[]]}))
        self.assertIsNone(cpu.get())

    def test_the_busctl_call(self):
        cpu = registry.resolve("fan.cpu_curve")
        answer = DemoStore.get(FAN_CURVE_DATA)

        def bus(argv, timeout=None):
            if "get-property" in argv:
                return SimpleNamespace(stdout="u 1\n")
            return SimpleNamespace(stdout=answer)

        with mock.patch.object(sysfs, "is_fake", return_value=False), \
                mock.patch("laptux.vendors.asus.dbus.run", side_effect=bus) as calls, \
                mock.patch.object(fancurves, "run") as setter:
            cpu.set(cpu.parse(GOOD))
        self.assertIn(["busctl", "--system", "--json=short", "call", "xyz.ljones.Asusd", "/xyz/ljones",
                       "xyz.ljones.FanCurves", "FanCurveData", "u", "1"], [c.args[0] for c in calls.call_args_list])
        argv = setter.call_args.args[0]
        self.assertEqual(argv[:8], ["busctl", "--system", "call", "xyz.ljones.Asusd", "/xyz/ljones",
                                    "xyz.ljones.FanCurves", "SetFanCurve", "u(sayayb)"])
        self.assertEqual(argv[8:11], ["1", "CPU", "8"])
        self.assertEqual(argv[11:19], ["0", "26", "51", "90", "128", "179", "230", "255"])
        self.assertEqual(argv[19:], ["8", "30", "40", "50", "60", "70", "80", "90", "100", "true"])


class AsusdThatDoesNotAnswer(FakeMachineTest):
    """asusd runs but Laptux cannot reach it: the curves stay with asusd, nothing is written."""

    profile = "rog-zephyrus-g14"

    def setUp(self):
        super().setUp()
        data = {k: v for k, v in DemoStore.load().items() if not k.startswith("dbus:")}
        self.write("/demo/state.json", json.dumps(data))

    def test_hands_off(self):
        cpu = registry.resolve("fan.cpu_curve")
        self.assertIsInstance(cpu, AsusdCpuFanCurve)
        self.assertIsNone(cpu.get())
        with self.assertRaises(CommandError):
            privileged.apply_local(cpu, cpu.parse(GOOD))
        state.remember("fan.cpu_curve", GOOD)  # left from before asusd was installed
        self.assertEqual(helper.main(["restore"]), EXIT_OK)
        self.assertEqual(self.read(NODE + "/pwm1_enable"), "2")

    def test_the_sysfs_backend_once_asusd_is_gone(self):
        DemoStore.set("service:asusd.service", "inactive")
        self.assertIsInstance(registry.resolve("fan.cpu_curve"), CpuFanCurve)
