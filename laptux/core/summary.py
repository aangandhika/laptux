"""Human-readable explanations shared by the CLI and the GUI."""

from __future__ import annotations

from ..backends.generic.gpu import GpuInfo
from ..backends.generic.power_supply import BatteryInfo
from .i18n import N_, _

# Required in the About dialog and the README (SPEC.md §14).
DISCLAIMER = N_("Laptux is an independent project and is not affiliated with, endorsed by, or sponsored by Lenovo, "
                "Micro-Star International (MSI), or any other laptop manufacturer. All trademarks belong to their "
                "respective owners.")
DESCRIPTION = N_("Battery, power and device settings for laptops on Linux.")


def format_duration(hours: float | None) -> str:
    if hours is None:
        return ""
    minutes = int(round(hours * 60))
    if minutes < 60:
        return _("{minutes} min").format(minutes=minutes)
    return _("{hours} h {minutes} min").format(hours=minutes // 60, minutes=minutes % 60)


def gpu_state(gpu: GpuInfo, ac: bool | None) -> tuple[str, str]:
    """(label, colour) of a GPU's power state, for its pill on the dashboard and the Performance page.

    A sleeping GPU is grey. An active discrete GPU is yellow on battery, where it costs battery life, and green on
    the adapter, where it may work freely (the maintainer's choice, 9 December 2026). An active integrated GPU stays
    grey: it drives the screen.
    """
    if gpu.runtime_status in ("", "unsupported") and not gpu.power_state:
        return _("On"), "muted"
    if gpu.sleeping or gpu.integrated:
        return (_("Sleeping") if gpu.sleeping else _("Active")), "muted"
    return _("Active"), ("warn" if ac is False else "good")


def battery_state(bat: BatteryInfo | None, ac: bool | None, charge_mode: str | None,
                  mode_label: str | None = None) -> tuple[str, str]:
    """(headline, explanation) for the current battery state.

    `mode_label` is what this laptop calls the charging mode (a vendor label such as "Conservation mode",
    or the generic one); see `registry.choice_label`.
    """
    if mode_label is None and charge_mode:
        from ..backends.generic.battery import charge_mode_choice

        mode_label = charge_mode_choice(charge_mode).label
    mode = _(mode_label) if mode_label else ""
    if bat is None:
        return _("No battery"), _("Running from the adapter.")
    status = bat.status
    if status == "Not charging" or (status == "Unknown" and ac):
        if charge_mode == "conservation":
            return (_("Plugged in, not charging"),
                    _("{mode} is holding the battery at its limit. "
                      "The laptop is running directly from the adapter and the battery is resting.").format(mode=mode))
        return (_("Plugged in, not charging"),
                _("The battery reached its charge limit. The laptop is running directly from the adapter."))
    if status == "Charging":
        detail = []
        remaining = format_duration(bat.hours_remaining)
        if remaining:
            detail.append(_("About {time} until full.").format(time=remaining))
        if charge_mode == "rapid":
            detail.append(_("{mode} is on.").format(mode=mode))
        elif charge_mode == "conservation":
            detail.append(_("Charging will stop at the limit of {mode}.").format(mode=mode))
        return _("Charging"), " ".join(detail)
    if status == "Full":
        return _("Fully charged"), _("Running directly from the adapter.")
    if status == "Discharging":
        remaining = format_duration(bat.hours_remaining)
        return _("On battery"), (_("About {time} remaining.").format(time=remaining) if remaining else "")
    return _(status), ""


# Kernel battery states, listed so they get translated.
KERNEL_STATUSES = (N_("Charging"), N_("Discharging"), N_("Not charging"), N_("Full"), N_("Unknown"))

HEALTH_TEXT = {
    "good": N_("Good"),
    "fair": N_("Fair"),
    "poor": N_("Worn"),
    "unknown": N_("Unknown"),
}


def health_label(bat: BatteryInfo) -> str:
    return _(HEALTH_TEXT[bat.health_rating])
