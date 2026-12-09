"""The systemd units Laptux installs (data/systemd/).

Both units are wanted by multi-user.target, which therefore starts after them. An After= on a unit that
is itself ordered after multi-user.target makes an ordering cycle, and systemd breaks it by dropping the
Laptux unit: on the IdeaPad Gaming 3 (9 December 2026) power-profiles-daemon has
After=multi-user.target, so laptux-restore never ran at boot and laptux-shutdown never ran at a power off.
"""

import configparser
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UNITS = ("laptux-restore.service.in", "laptux-shutdown.service.in")
#: Units that start before multi-user.target on every systemd system (sysinit.target and earlier).
EARLY = {"local-fs.target", "systemd-modules-load.service", "sysinit.target"}


def unit(name: str) -> configparser.ConfigParser:
    parser = configparser.ConfigParser(strict=False, interpolation=None)
    parser.optionxform = str  # keep the key names as systemd writes them
    with open(os.path.join(ROOT, "data", "systemd", name), encoding="utf-8") as handle:
        parser.read_file(handle)
    return parser


class Units(unittest.TestCase):
    def test_ordered_only_after_units_that_start_before_multi_user(self):
        for name in UNITS:
            parsed = unit(name)
            self.assertEqual(parsed["Install"]["WantedBy"], "multi-user.target", name)
            after = set(parsed["Unit"].get("After", "").split())
            self.assertLessEqual(after, EARLY, f"{name}: {sorted(after - EARLY)} may start after multi-user.target")
            self.assertNotIn("Before", parsed["Unit"], name)

    def test_shutdown_unit_does_nothing_until_it_stops(self):
        service = unit("laptux-shutdown.service.in")["Service"]
        self.assertEqual(service["Type"], "oneshot")
        self.assertEqual(service["RemainAfterExit"], "yes")
        self.assertNotIn("ExecStart", service)
        self.assertEqual(service["ExecStop"], "@LIBEXECDIR@/laptux-helper shutdown")


if __name__ == "__main__":
    unittest.main()
