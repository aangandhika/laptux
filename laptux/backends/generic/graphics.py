"""GPU working mode on hybrid laptops (like Vantage's "Hybrid mode").

Laptops without a MUX switch (e.g. IdeaPad Gaming 3) cannot change the wiring
of the internal display, but the NVIDIA driver can still be kept off entirely
or used on demand. Two common tools are supported:

* `prime-select` (Ubuntu, Linux Mint, Pop!_OS, AnduinOS: package nvidia-prime)
* `envycontrol`  (popular on Arch and Fedora)
"""

from __future__ import annotations

from ...core.commands import output, run, which
from ...core.features import CHOICE, Choice, CommandFeature
from ...core.i18n import N_

GPU_MODE_TEXT = {
    "on-demand": (N_("Hybrid (on demand)"), N_("Integrated GPU drives the desktop; the NVIDIA GPU wakes up only for apps that ask for it. Recommended.")),
    "hybrid": (N_("Hybrid (on demand)"), N_("Integrated GPU drives the desktop; the NVIDIA GPU wakes up only for apps that ask for it. Recommended.")),
    "nvidia": (N_("NVIDIA always on"), N_("Everything renders on the NVIDIA GPU. Fastest, shortest battery life.")),
    "intel": (N_("Integrated only"), N_("The NVIDIA driver is not loaded at all. Longest battery life.")),
    "integrated": (N_("Integrated only"), N_("The NVIDIA driver is not loaded at all. Longest battery life.")),
}


def gpu_mode_choice(value: str) -> Choice:
    label, description = GPU_MODE_TEXT.get(value, (value, ""))
    return Choice(value, label, description)


class _GpuModeBase(CommandFeature):
    id = "gpu.mode"
    category = "gpu"
    kind = CHOICE
    title = N_("GPU mode")
    subtitle = N_("Takes effect after you restart the computer.")
    privileged = True
    needs_reboot = True
    volatile = False  # querying prime-select every few seconds would waste CPU

    def _choice_for(self, value: str) -> Choice:
        return gpu_mode_choice(value)


class PrimeSelect(_GpuModeBase):
    backend = "nvidia-prime (prime-select)"
    _MODES = ["on-demand", "nvidia", "intel"]

    def _available(self) -> bool:
        return which("prime-select") is not None and self._get() in self._MODES

    def _get(self):
        text = output(["prime-select", "query"], timeout=10) or ""
        return text.strip().splitlines()[-1].strip() if text.strip() else None

    def _choices(self):
        return [gpu_mode_choice(v) for v in self._MODES]

    def aliases(self):
        return {"hybrid": "on-demand", "integrated": "intel", "igpu": "intel", "dgpu": "nvidia"}

    def _set(self, value) -> None:
        run(["prime-select", value], timeout=180)


class EnvyControl(_GpuModeBase):
    backend = "envycontrol"
    _MODES = ["hybrid", "nvidia", "integrated"]

    def _available(self) -> bool:
        return which("envycontrol") is not None and self._get() in self._MODES

    def _get(self):
        text = output(["envycontrol", "--query"], timeout=10) or ""
        for mode in self._MODES:
            if mode in text.lower():
                return mode
        return None

    def _choices(self):
        return [gpu_mode_choice(v) for v in self._MODES]

    def aliases(self):
        return {"on-demand": "hybrid", "intel": "integrated", "igpu": "integrated", "dgpu": "nvidia"}

    def _set(self, value) -> None:
        run(["envycontrol", "-s", value], timeout=180)
