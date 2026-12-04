"""hwmon temperatures and fan speeds (SPEC.md §11.1)."""

import contextlib
import io
import json
import unittest

from laptux import cli
from laptux.backends.generic.sensors import FAN, TEMPERATURE, read_sensors
from tests.helpers import FakeMachineTest


class ThinkPadSensors(FakeMachineTest):
    profile = "thinkpad-t14"

    def test_temperatures_then_fans(self):
        readings = read_sensors()
        kinds = [r.id for r in readings]
        self.assertEqual(kinds, sorted(kinds, key=lambda k: k != TEMPERATURE))
        by_label = {r.label: r for r in readings}
        self.assertEqual(by_label["CPU · Package id 0"].value, 52.0)
        self.assertEqual(by_label["CPU · Package id 0"].text(), "52 °C")
        self.assertEqual(by_label["ThinkPad · fan 1"].id, FAN)
        self.assertEqual(by_label["ThinkPad · fan 1"].text(), "2280 RPM")
        self.assertIn("Mainboard", by_label)  # unlabeled input: just the chip

    def test_repeated_labels_get_a_number(self):
        # A second SSD (or two fans that a driver labels alike): the GUI keeps one row per label.
        self.assertIn("SSD · Composite", [r.label for r in read_sensors()])
        self.write("/sys/class/hwmon/hwmon9/name", "nvme")
        self.write("/sys/class/hwmon/hwmon9/temp1_input", "43000")
        self.write("/sys/class/hwmon/hwmon9/temp1_label", "Composite")
        labels = [r.label for r in read_sensors()]
        self.assertNotIn("SSD · Composite", labels)
        self.assertIn("SSD · Composite 1", labels)
        self.assertIn("SSD · Composite 2", labels)
        self.assertEqual(len(labels), len(set(labels)))

    def test_nonsense_values_are_skipped(self):
        self.write("/sys/class/hwmon/hwmon9/name", "broken")
        self.write("/sys/class/hwmon/hwmon9/temp1_input", "-273000")
        self.write("/sys/class/hwmon/hwmon9/temp2_input", "n/a")
        self.assertNotIn("broken", [r.chip for r in read_sensors()])

    def test_status_json_lists_sensors(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(cli.main(["status", "--json"]), 0)
        sensors = json.loads(out.getvalue())["sensors"]
        self.assertIn({"id": FAN, "chip": "thinkpad", "label": "ThinkPad · fan 1", "value": 2280.0, "unit": "RPM"},
                      sensors)


class NoSensors(FakeMachineTest):
    def test_no_hwmon_means_no_readings(self):
        import shutil

        shutil.rmtree(self.path("/sys/class/hwmon"))
        self.assertEqual(read_sensors(), [])


if __name__ == "__main__":
    unittest.main()
