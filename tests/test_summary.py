"""Texts and colours shared by the CLI and the GUI (laptux/core/summary.py)."""

import unittest

from laptux.backends.generic.gpu import GpuInfo
from laptux.core.summary import gpu_state


def gpu(runtime_status="active", power_state="D0", integrated=False):
    return GpuInfo("0000:01:00.0", "0x10de", "0x25a2", "GeForce RTX 3050 Mobile", "nvidia", integrated,
                   runtime_status, power_state)


class GpuState(unittest.TestCase):
    """The maintainer's colours (9 December 2026): grey asleep; awake yellow on battery, green on the adapter."""

    def test_sleeping_is_grey(self):
        self.assertEqual(gpu_state(gpu("suspended", "D3cold"), False), ("Sleeping", "muted"))
        self.assertEqual(gpu_state(gpu("active", "D3hot"), True), ("Sleeping", "muted"))

    def test_active_on_battery_is_yellow(self):
        self.assertEqual(gpu_state(gpu(), False), ("Active", "warn"))

    def test_active_on_the_adapter_is_green(self):
        self.assertEqual(gpu_state(gpu(), True), ("Active", "good"))
        self.assertEqual(gpu_state(gpu(), None), ("Active", "good"))  # no adapter reported: not known to drain

    def test_integrated_gpu_stays_grey(self):
        self.assertEqual(gpu_state(gpu(integrated=True), False), ("Active", "muted"))
        self.assertEqual(gpu_state(gpu("suspended", "D3hot", integrated=True), False), ("Sleeping", "muted"))

    def test_without_power_management(self):
        self.assertEqual(gpu_state(gpu("unsupported", ""), False), ("On", "muted"))


if __name__ == "__main__":
    unittest.main()
