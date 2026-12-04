"""Samsung plugin: Galaxy Book laptops through the `samsung-galaxybook` driver (Linux 6.15+).

* Power modes (`platform_profile`), the charge limit (`charge_control_end_threshold` only) and the
  keyboard backlight (`samsung-galaxybook::kbd_backlight`) use standard interfaces, so the generic
  backends handle them. This plugin gives them Samsung's wording.
* USB charging while off, power on when the lid opens, and blocking the camera and microphone are
  firmware attributes (`/sys/class/firmware-attributes/samsung-galaxybook/`), handled here.

See docs/vendors/samsung.md.
"""

from __future__ import annotations

from ...core.i18n import N_
from ...core.manifest import WriteRule
from ...core.model import END_THRESHOLD
from ...core.plugins import Vendor
from .support import DEVICES, MODULES, checks, describe_device

VENDOR = Vendor(
    id="samsung",
    name="Samsung",
    sys_vendors=("SAMSUNG ELECTRONICS CO., LTD.",),
    modules=("samsung_galaxybook",),
    min_kernel="6.15",
)

__all__ = ["BACKENDS", "DEVICES", "LABELS", "MODULES", "VENDOR", "WRITE_MANIFEST", "checks", "describe_device"]

BACKENDS: dict[str, list] = {}

# Samsung's wording (SPEC.md §9). The driver maps Samsung's performance modes onto platform_profile;
# a model with both Silent (low-power) and Quiet (quiet) would otherwise show two "Quiet" buttons.
LABELS: dict[str, dict] = {
    "power.profile": {
        "subtitle": N_("Also switchable with Fn+F11."),
        "choices": {
            "low-power": (N_("Silent"), N_("Lowest fan noise and power draw. Best on battery.")),
            "quiet": (N_("Quiet"), N_("Quiet fans with a little more performance than Silent.")),
            "balanced": (N_("Optimized"), N_("Intelligent cooling: adapts performance and fan speed to what you are "
                                             "doing.")),
            "performance": (N_("High performance"), N_("Maximum CPU and GPU power with faster fans. Best when "
                                                       "plugged in.")),
        },
    },
    "keyboard.backlight": {"subtitle": N_("Fn+F9 changes it from the keyboard.")},
    END_THRESHOLD: {"subtitle": N_("Percent. Samsung's Windows apps call this Battery Saver and use 50 to 90; "
                                   "100 turns it off.")},
}

WRITE_MANIFEST: tuple[WriteRule, ...] = ()
