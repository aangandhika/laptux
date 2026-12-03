import os
import shutil
import tempfile
import unittest

from laptux.core import sysfs
from laptux.core.sysfs import SysfsRoot, initial_root


class InitialRootTest(unittest.TestCase):
    def test_users_may_point_at_a_recorded_tree(self):
        self.assertEqual(initial_root({"LAPTUX_SYSFS_ROOT": "/tmp/tree"}, euid=1000), "/tmp/tree")

    def test_root_ignores_the_variable(self):
        self.assertEqual(initial_root({"LAPTUX_SYSFS_ROOT": "/tmp/tree"}, euid=0), "/")

    def test_default_is_the_real_system(self):
        self.assertEqual(initial_root({}, euid=1000), "/")
        self.assertEqual(initial_root({"LAPTUX_SYSFS_ROOT": ""}, euid=1000), "/")


class SysfsRootTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="laptux-sysfs-")
        self.root = SysfsRoot(self.tmp)
        os.makedirs(self.root.path("/sys/class/leds/x::kbd_backlight"))
        os.makedirs(self.root.path("/etc"))
        with open(self.root.path("/sys/class/leds/x::kbd_backlight/brightness"), "w") as handle:
            handle.write("1\n")
        with open(self.root.path("/sys/class/leds/x::kbd_backlight/max_brightness"), "w") as handle:
            handle.write("2\n")
        with open(self.root.path("/etc/shadow"), "w") as handle:
            handle.write("secret\n")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_paths_resolve_inside_the_root(self):
        self.assertTrue(self.root.is_fake)
        self.assertEqual(self.root.path("/sys/class"), os.path.join(self.tmp, "sys", "class"))
        self.assertEqual(self.root.glob("/sys/class/leds/*"), [self.root.path("/sys/class/leds/x::kbd_backlight")])
        self.assertEqual(self.root.read_int(self.root.path("/sys/class/leds/x::kbd_backlight/brightness")), 1)

    def test_real_root_leaves_paths_alone(self):
        real = SysfsRoot("/")
        self.assertFalse(real.is_fake)
        self.assertEqual(real.path("/sys/class"), "/sys/class")

    def test_writes_are_checked_like_the_kernel_would(self):
        brightness = self.root.path("/sys/class/leds/x::kbd_backlight/brightness")
        self.root.write(brightness, 2)
        self.assertEqual(self.root.read(brightness), "2")
        with self.assertRaises(sysfs.SysfsError):
            self.root.write(brightness, 3)

    def test_inside_sys_follows_symlinks(self):
        inside = self.root.path("/sys/class/leds/x::kbd_backlight/brightness")
        escape = self.root.path("/sys/class/leds/escape")
        os.symlink(self.root.path("/etc/shadow"), escape)
        self.assertTrue(self.root.inside_sys(inside))
        self.assertFalse(self.root.inside_sys(escape))
        self.assertFalse(self.root.inside_sys(self.root.path("/sys/../etc/shadow")))


if __name__ == "__main__":
    unittest.main()
