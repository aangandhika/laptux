"""Fan curves (PK-X04): the value, its text form and the checks every curve passes before it is written."""

import unittest
from unittest import mock

from laptux.core import curves, manifest, model, registry
from laptux.core.curves import FIRMWARE, Curve
from laptux.core.features import CURVE, Feature
from laptux.core.manifest import WriteRule

GOOD = "30:0,40:10,50:20,60:35,70:50,80:70,90:90,100:100"
#: The example in asusctl's tests (rog-profiles, fan_curve_set.rs), in its own notation.
ASUSCTL = "30c:1%,49c:2%,59c:3%,69c:4%,79c:31%,89c:49%,99c:56%,109c:58%"


class Points(Feature):
    id = "fan.cpu_curve"
    kind = CURVE

    def curve_size(self) -> int:
        return 8


class Text(unittest.TestCase):
    def test_points_and_firmware(self):
        curve = curves.parse(GOOD, 8)
        self.assertEqual(curve.points[0], (30, 0))
        self.assertEqual(curve.points[-1], (100, 100))
        self.assertEqual(curves.to_str(curve), GOOD)
        self.assertIs(curves.parse("firmware", 8), FIRMWARE)
        self.assertIs(curves.parse(" Firmware ", 8), FIRMWARE)
        self.assertEqual(curves.to_str(FIRMWARE), "firmware")
        self.assertTrue(FIRMWARE.firmware)
        self.assertFalse(curve.firmware)

    def test_asusctl_notation_and_spaces(self):
        curve = curves.parse(ASUSCTL, 8)
        self.assertEqual(curve.points[4], (79, 31))
        self.assertEqual(curves.parse(" 30 : 0 , 40:10,50:20,60:35,70:50,80:70,90:90,100:100", 8),
                         curves.parse(GOOD, 8))

    def test_bad_text(self):
        for text in ("", "fast", "30-0,40-10", "30:x,40:10", "30:0;40:10", "-5:0", "30:0:1"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                curves.parse(text, 8)

    def test_text_fits_the_helper(self):
        # laptux-helper takes values of up to 64 characters from [A-Za-z0-9_.:,+-].
        widest = curves.to_str(Curve(tuple((120, 100) for _ in range(8))))
        self.assertLessEqual(len(widest), 64)


class Checks(unittest.TestCase):
    def refuse(self, points, size=8, message=""):
        with self.assertRaises(ValueError) as caught:
            curves.check(Curve(tuple(points)), size)
        self.assertIn(message, str(caught.exception))

    def test_good_curves_pass(self):
        curves.check(curves.parse(GOOD, 8), 8)
        curves.check(curves.parse(ASUSCTL, 8), 8)
        curves.check(FIRMWARE, 8)
        # Equal neighbours are fine, as for asus-wmi.
        curves.check(Curve(((30, 0), (30, 0), (50, 20), (60, 20), (70, 40), (80, 60), (90, 80), (100, 100))), 8)

    def test_point_count(self):
        self.refuse([(30, 0), (90, 100)], message="8")

    def test_ranges(self):
        points = list(curves.parse(GOOD, 8).points)
        self.refuse(points[:7] + [(121, 100)], message="120")
        self.refuse(points[:7] + [(100, 101)], message="100%")

    def test_nothing_goes_down(self):
        points = list(curves.parse(GOOD, 8).points)
        self.refuse([points[1], points[0], *points[2:]], message="°C")
        speeds = points[:5] + [(80, 40)] + points[6:]  # 50 %, 40 %, 90 %
        self.refuse(speeds, message="40%")

    def test_floor(self):
        # Fans off whatever the temperature (seen in an asusctl issue for the GPU fan).
        self.refuse([(30 + 10 * i, 0) for i in range(8)], message="80 °C")
        # Fast enough at 80 °C, too slow at 90 °C.
        self.refuse([(30, 0), (40, 0), (50, 0), (60, 10), (70, 20), (80, 25), (90, 35), (100, 100)],
                    message="90 °C")
        # The floor reads the last point at or below the temperature: a curve that starts above 90 °C has
        # nothing below it and is refused.
        self.refuse([(91 + i, 100) for i in range(8)], message="80 °C")

    def test_speed_at(self):
        points = curves.parse(GOOD, 8).points
        self.assertEqual(curves.speed_at(points, 20), 0)
        self.assertEqual(curves.speed_at(points, 30), 0)
        self.assertEqual(curves.speed_at(points, 85), 70)
        self.assertEqual(curves.speed_at(points, 200), 100)


class Raw(unittest.TestCase):
    def test_every_percent_survives_the_driver(self):
        for percent in range(101):
            raw = curves.percent_to_raw(percent)
            self.assertLessEqual(raw, 255)
            self.assertEqual(100 * raw // 255, percent, percent)  # what asus-wmi hands the firmware
            self.assertEqual(curves.raw_to_percent(raw), percent, percent)  # what Laptux reads back

    def test_factory_values(self):
        # asus-wmi reads the factory curve in percent and shows 255 × percent / 100, rounded down.
        for percent in range(101):
            self.assertEqual(curves.raw_to_percent(255 * percent // 100), percent, percent)


class AsAFeature(unittest.TestCase):
    def test_parse_text_and_labels(self):
        feature = Points()
        curve = feature.parse(GOOD)
        self.assertEqual(feature.to_str(curve), GOOD)
        self.assertEqual(feature.describe_value(curve), "Custom curve")
        self.assertEqual(feature.describe_value(FIRMWARE), "Firmware curve")
        self.assertEqual(feature.describe_value(None), "Unknown")
        self.assertIs(feature.parse(curve), curve)
        with self.assertRaises(ValueError):
            feature.parse("30:0,90:100")
        self.assertIn("30 °C 0%", curves.summary(curve))
        self.assertEqual(curves.summary(FIRMWARE), "")

    def test_manifest_checks_again(self):
        feature = Points()
        rule = WriteRule("fan.cpu_curve", ("/sys/x",), values=manifest.CURVE, low=0, high=100)
        with mock.patch.object(manifest, "rules_for", return_value=[rule]):
            manifest.check_value(feature, curves.parse(GOOD, 8))
            manifest.check_value(feature, FIRMWARE)
            # A curve that skipped the feature's checks (built in code) is still refused.
            with self.assertRaises(manifest.ManifestError):
                manifest.check_value(feature, Curve(((30, 0),) * 8))
            # The rule's own temperature range: 109 °C is beyond this rule's 100 °C.
            with self.assertRaises(manifest.ManifestError):
                manifest.check_value(feature, curves.parse(ASUSCTL, 8))
            with self.assertRaises(manifest.ManifestError):
                manifest.check_value(feature, "firmware")


class Order(unittest.TestCase):
    def test_curves_after_the_power_mode(self):
        values = {"fan.cpu_curve": FIRMWARE, "power.profile": "quiet", "keyboard.fn_lock": True}
        order = [fid for fid, _value in registry.write_order(values)]
        self.assertEqual(order[-1], "fan.cpu_curve")
        self.assertLess(order.index("power.profile"), order.index("fan.cpu_curve"))
        for fid in model.FAN_CURVE_IDS:
            self.assertIn(fid, model.FEATURE_IDS)
            self.assertIn(fid, model.REAPPLY_AFTER["power.profile"])

    def test_nothing_to_write_again_when_restore_is_off(self):
        data = {"restore": False, "settings": {"fan.cpu_curve": GOOD}}
        self.assertEqual(registry.follow_ups({"power.profile"}, data), [])


if __name__ == "__main__":
    unittest.main()
