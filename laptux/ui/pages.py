"""The pages shown in the sidebar."""

from __future__ import annotations

import json
import os

from gi.repository import Adw, Gdk, GLib, Gtk

from ..backends.generic import firmware_attributes
from ..core import doctor, offcharge, registry, report, sysfs
from ..core import prefs as ui_prefs
from ..core.commands import CommandError, run, which
from ..core.i18n import LANGUAGES, N_, _, active_language
from ..core.model import END_THRESHOLD, FAN_CURVE_IDS, START_THRESHOLD
from ..core.summary import DISCLAIMER, battery_state, format_duration, gpu_state, health_label
from .controller import run_in_thread
from .themes import THEME_BY_ID, THEMES
from .widgets import (
    ChoiceGroupBinding,
    ModeButtonsBinding,
    SwitchBinding,
    binding_for,
    experimental_badge,
    info_row,
    pill,
    set_pill,
)


class Page(Adw.PreferencesPage):
    page_id = ""
    title = ""
    icon = ""

    @classmethod
    def wanted(cls) -> bool:
        """Pages that only some laptops need say so here; the window leaves them out elsewhere."""
        return True

    def __init__(self, window):
        super().__init__()
        self.window = window
        self.controller = window.controller
        self.bindings = []
        self.build()
        self.update()

    def has(self, feature_id: str) -> bool:
        return feature_id in self.controller.features

    def keep(self, binding):
        if binding is not None:
            self.bindings.append(binding)
        return binding

    def build(self) -> None:
        raise NotImplementedError

    def update(self) -> None:
        for binding in self.bindings:
            binding.sync()
        self.update_extra()

    def update_extra(self) -> None:
        pass

    def empty_group(self, title: str, text: str) -> Adw.PreferencesGroup:
        group = Adw.PreferencesGroup(title=title)
        row = Adw.ActionRow(title=text)
        row.add_prefix(Gtk.Image.new_from_icon_name("dialog-information-symbolic"))
        group.add(row)
        return group


def _card() -> Gtk.Box:
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    box.add_css_class("card")
    box.add_css_class("card-pad")
    return box


def _stat(label: str) -> tuple[Gtk.Box, Gtk.Label]:
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, hexpand=True)
    value = Gtk.Label(xalign=0)
    value.add_css_class("stat-value")
    caption = Gtk.Label(label=label, xalign=0)
    caption.add_css_class("stat-label")
    box.append(value)
    box.append(caption)
    return box, value


# ---------------------------------------------------------------------------
class DashboardPage(Page):
    page_id, title, icon = "dashboard", N_("My device"), "computer-symbolic"

    def build(self) -> None:
        c = self.controller
        dev, sysinfo = c.device, c.system

        hero_group = Adw.PreferencesGroup()
        hero = Gtk.Box(spacing=16)
        hero.add_css_class("card")
        hero.add_css_class("card-pad")
        image = Gtk.Image.new_from_icon_name("computer-symbolic")
        image.set_pixel_size(56)
        hero.append(image)
        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, valign=Gtk.Align.CENTER)
        name = Gtk.Label(label=dev.display_name, xalign=0, wrap=True)
        name.add_css_class("hero-name")
        details = [x for x in (
            _("Machine type {mt}").format(mt=dev.machine_type) if dev.machine_type else "",
            f"BIOS {dev.bios_version}" if dev.bios_version else "",
            sysinfo.os_name,
        ) if x]
        sub = Gtk.Label(label="  ·  ".join(details), xalign=0, wrap=True)
        sub.add_css_class("hero-sub")
        text.append(name)
        text.append(sub)
        hero.append(text)
        hero_group.add(hero)
        self.add(hero_group)
        self.notice_titles = [check.title for check in c.notices]
        if c.notices:
            self.add(self._notice_group(c.notices))

        flow = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=False, max_children_per_line=2,
                           min_children_per_line=1, column_spacing=12, row_spacing=12)

        # Battery card
        battery = _card()
        header = Gtk.Box(spacing=8)
        title = Gtk.Label(label=_("Battery"), xalign=0, hexpand=True)
        title.add_css_class("card-title")
        self.mode_pill = pill("", "accent")
        header.append(title)
        header.append(self.mode_pill)
        battery.append(header)
        self.percent = Gtk.Label(xalign=0)
        self.percent.add_css_class("big-percent")
        battery.append(self.percent)
        self.level = Gtk.LevelBar(min_value=0, max_value=100)
        self.level.add_css_class("battery-level")
        for offset in ("low", "high", "full"):
            self.level.remove_offset_value(offset)
        battery.append(self.level)
        self.headline = Gtk.Label(xalign=0, wrap=True)
        self.headline.add_css_class("heading")
        battery.append(self.headline)
        self.detail = Gtk.Label(xalign=0, wrap=True)
        self.detail.add_css_class("dim-label")
        battery.append(self.detail)
        stats = Gtk.Box(spacing=12, margin_top=6)
        box, self.stat_health = _stat(_("Health"))
        stats.append(box)
        box, self.stat_cycles = _stat(_("Cycles"))
        stats.append(box)
        box, self.stat_power = _stat(_("Power"))
        stats.append(box)
        battery.append(stats)
        flow.append(battery)

        # Power card
        power = _card()
        header = Gtk.Box(spacing=8)
        title = Gtk.Label(label=_("Power mode"), xalign=0, hexpand=True)
        title.add_css_class("card-title")
        header.append(title)
        badge = experimental_badge(c.features.get("power.profile"))
        if badge is not None:
            header.append(badge)
        power.append(header)
        if self.has("power.profile"):
            binding = self.keep(ModeButtonsBinding(self, "power.profile"))
            binding.box.set_margin_top(6)
            power.append(binding.box)
            power.append(binding.description)
        else:
            label = Gtk.Label(label=_("Not available on this device."), xalign=0, wrap=True)
            label.add_css_class("dim-label")
            power.append(label)
        self.gpu_line = Gtk.Box(spacing=8, margin_top=10)
        self.gpu_label = Gtk.Label(xalign=0, hexpand=True, wrap=True)
        self.gpu_pill = pill("", "muted")
        self.gpu_line.append(self.gpu_label)
        self.gpu_line.append(self.gpu_pill)
        power.append(self.gpu_line)
        flow.append(power)

        cards = Adw.PreferencesGroup()
        cards.add(flow)
        self.add(cards)

        quick = Adw.PreferencesGroup(title=_("Quick settings"))
        rows = 0
        if self.has("battery.charge_mode"):
            labels = {ch.value: _(ch.label) for ch in c.choices.get("battery.charge_mode", [])}
            if "conservation" in labels:
                b = self.keep(SwitchBinding(self, "battery.charge_mode", labels["conservation"],
                                            _("Stop charging below 100% while plugged in. Recommended "
                                              "if the charger is connected all day."),
                                            on_value="conservation", off_value="standard"))
                quick.add(b.row)
                rows += 1
            if "rapid" in labels:
                b = self.keep(SwitchBinding(self, "battery.charge_mode", labels["rapid"],
                                            _("Charge faster when you are in a hurry."),
                                            on_value="rapid", off_value="standard"))
                quick.add(b.row)
                rows += 1
        for fid in ("usb.always_on", "keyboard.fn_lock", "keyboard.backlight", "audio.mic_mute"):
            if self.has(fid):
                self.keep(binding_for(self, fid, quick))
                rows += 1
        if rows:
            self.add(quick)

    @staticmethod
    def _notice_group(notices) -> Adw.PreferencesGroup:
        """Vendor checks worth reading, such as a missing driver (SPEC.md §11.3), with a link to the docs."""
        icons = {"error": ("dialog-error-symbolic", "error-icon"), "warn": ("dialog-warning-symbolic", "warn-icon")}
        group = Adw.PreferencesGroup()
        for check in notices:
            row = Adw.ActionRow(title=check.title, subtitle=check.detail)
            icon_name, css = icons.get(check.level, ("dialog-information-symbolic", "dim-label"))
            image = Gtk.Image.new_from_icon_name(icon_name)
            image.add_css_class(css)
            row.add_prefix(image)
            if check.url:
                link = Gtk.LinkButton(uri=check.url, label=_("Learn more"), valign=Gtk.Align.CENTER)
                row.add_suffix(link)
            group.add(row)
        return group

    def update_extra(self) -> None:
        c = self.controller
        bat = c.batteries[0] if c.batteries else None
        mode = c.values.get("battery.charge_mode")
        headline, detail = battery_state(bat, c.ac, mode, registry.choice_label(
            c.features.get("battery.charge_mode"), mode, "") if mode else None)
        self.headline.set_label(headline)
        self.detail.set_label(detail)
        self.detail.set_visible(bool(detail))
        if bat and bat.capacity is not None:
            self.percent.set_label(f"{bat.capacity}%")
            self.level.set_value(bat.capacity)
        else:
            self.percent.set_label("—")
            self.level.set_value(0)
        self.stat_health.set_label(f"{bat.health_percent:.0f}% · {health_label(bat)}"
                                   if bat and bat.health_percent else "—")
        self.stat_cycles.set_label(str(bat.cycle_count) if bat and bat.cycle_count is not None else "—")
        self.stat_power.set_label(f"{bat.power_w:.1f} W" if bat and bat.power_w else "0 W")

        feature = c.features.get("battery.charge_mode")
        if feature is not None and mode is not None:
            set_pill(self.mode_pill, feature.describe_value(mode), "muted" if mode == "standard" else "accent")
            self.mode_pill.set_visible(True)
        elif c.values.get(END_THRESHOLD):
            set_pill(self.mode_pill, _("Limit {end}%").format(end=c.values[END_THRESHOLD]), "accent")
            self.mode_pill.set_visible(True)
        else:
            self.mode_pill.set_visible(False)

        discrete = next((g for g in c.gpus if not g.integrated), None)
        self.gpu_line.set_visible(discrete is not None)
        if discrete is not None:
            self.gpu_label.set_label(discrete.name)
            set_pill(self.gpu_pill, *gpu_state(discrete, c.ac))


# ---------------------------------------------------------------------------
class BatteryPage(Page):
    page_id, title, icon = "battery", N_("Battery"), "battery-level-80-charging-symbolic"

    HEALTH_ROWS = [
        ("health", N_("Health")), ("capacity", N_("Charge")), ("status", N_("Status")),
        ("full", N_("Full charge capacity")), ("design", N_("Design capacity")), ("cycles", N_("Cycle count")),
        ("power", N_("Power")), ("voltage", N_("Voltage")), ("time", N_("Time estimate")),
        ("model", N_("Manufacturer and model")), ("technology", N_("Technology")),
    ]

    def build(self) -> None:
        c = self.controller
        any_control = False
        if self.has("battery.charge_mode"):
            binding = self.keep(ChoiceGroupBinding(self, "battery.charge_mode"))
            self.add(binding.group)
            any_control = True
        self.full_charge_switch = None
        mode_choices = [choice.value for choice in c.choices.get(offcharge.CHARGE_MODE, [])]
        if offcharge.offered(c.features.get(offcharge.CHARGE_MODE), mode_choices):
            group = Adw.PreferencesGroup()
            self.full_charge_row = Adw.ActionRow(
                title=_("Charge to full while off"),
                subtitle=_("Off: the charging mode also holds while the laptop is off. On: shut down with the "
                           "charger in and the battery charges to 100%; the charging mode comes back when you "
                           "start the laptop."))
            self.full_charge_switch = Gtk.Switch(valign=Gtk.Align.CENTER)
            self.full_charge_row.add_suffix(self.full_charge_switch)
            self.full_charge_row.set_activatable_widget(self.full_charge_switch)
            self._full_charge_syncing = False
            self.full_charge_dialog = None
            self.full_charge_switch.connect("notify::active", self._on_full_charge)
            group.add(self.full_charge_row)
            self.add(group)
        if self.has(END_THRESHOLD):
            description = (_("Start charging below the first value and stop at the second.")
                           if self.has(START_THRESHOLD) else _("Charging stops at this level while plugged in."))
            group = Adw.PreferencesGroup(title=_("Charge thresholds"), description=description)
            badge = experimental_badge(self.controller.features.get(END_THRESHOLD))
            if badge is not None:
                group.set_header_suffix(badge)
            self.keep(binding_for(self, END_THRESHOLD, group))
            self.add(group)
            any_control = True
        if self.has("battery.charge_behaviour"):
            group = Adw.PreferencesGroup()
            self.keep(binding_for(self, "battery.charge_behaviour", group))
            self.add(group)
            any_control = True
        if not any_control:
            self.add(self.empty_group(_("Charging"), _("No charge control was found. See System → Diagnostics.")))

        self.health_rows = []
        for bat in c.batteries:
            title = _("Battery health") + (f" ({bat.name})" if len(c.batteries) > 1 else "")
            group = Adw.PreferencesGroup(title=title)
            rows = {}
            for key, label in self.HEALTH_ROWS:
                row, value = info_row(_(label))
                if key == "health":
                    rows["health_pill"] = pill("", "good")
                    row.add_suffix(rows["health_pill"])
                group.add(row)
                rows[key] = (row, value)
            self.add(group)
            self.health_rows.append(rows)

        adapter = Adw.PreferencesGroup(title=_("Adapter"))
        row, self.adapter_label = info_row(_("Power adapter"))
        row.add_prefix(Gtk.Image.new_from_icon_name("ac-adapter-symbolic"))
        adapter.add(row)
        self.add(adapter)

        persistent = [f for f in c.features.values() if f.persist and f.privileged]
        if persistent:
            group = Adw.PreferencesGroup(title=_("Startup"))
            self.restore_row = Adw.ActionRow(
                title=_("Re-apply battery settings after restart"),
                subtitle=_("Most firmware remembers them anyway; this is a safety net."))
            self.restore_switch = Gtk.Switch(valign=Gtk.Align.CENTER)
            self.restore_row.add_suffix(self.restore_switch)
            self.restore_row.set_activatable_widget(self.restore_switch)
            self._restore_syncing = False
            self.restore_switch.connect("notify::active", self._on_restore)
            group.add(self.restore_row)
            self.add(group)
        else:
            self.restore_switch = None

    def _on_full_charge(self, switch, _pspec) -> None:
        if self._full_charge_syncing:
            return
        if not switch.get_active():
            self.apply_full_charge(False)
            return
        self._full_charge_syncing = True
        switch.set_active(False)  # stays off until the warning is confirmed
        self._full_charge_syncing = False
        self.full_charge_dialog = self._full_charge_warning()

    def _full_charge_warning(self):
        """What Charge to full while off does and costs, before it turns on (laptux.core.offcharge)."""
        heading = _("Charge to full while off?")
        body = _(
            "When you shut the laptop down, Laptux turns the charging mode (such as Conservation mode) off, so "
            "the battery charges to 100% while the laptop is off and plugged in. When the laptop starts again, "
            "Laptux turns the charging mode back on.\n\n"
            "Before you turn it on:\n"
            "• Only a shut down counts. A restart or sleep keeps the charging mode.\n"
            "• A battery that stays at 100% wears out faster. If you start the laptop with a full battery and "
            "keep it on the charger, the battery can stay near 100% until you unplug it. Leave this off if the "
            "laptop is on the charger most of the time.\n"
            "• Dual boot: if Windows or another system starts next, the charging mode stays off there until "
            "Linux starts again.\n"
            "• Holding the power button down or a power cut skips this step: the charging mode stays on.")
        legacy = not hasattr(Adw, "AlertDialog")  # libadwaita 1.4 only has the older MessageDialog
        dialog = Adw.MessageDialog.new(self.window, heading, body) if legacy else Adw.AlertDialog.new(heading, body)
        dialog.add_response("cancel", _("_Cancel"))
        dialog.add_response("enable", _("_Turn On"))
        dialog.set_response_appearance("enable", Adw.ResponseAppearance.SUGGESTED)
        dialog.set_default_response("cancel")
        dialog.set_close_response("cancel")
        dialog.connect("response", self._on_full_charge_response)
        if not legacy:  # AdwDialog::closed, also when closed without an answer
            dialog.connect("closed", lambda *_a: setattr(self, "full_charge_dialog", None))
        if legacy:
            dialog.present()
        else:
            dialog.present(self.window)
        return dialog

    def _on_full_charge_response(self, _dialog, response) -> None:
        self.full_charge_dialog = None
        if response == "enable":
            self.apply_full_charge(True)

    def apply_full_charge(self, enabled: bool) -> None:
        self.full_charge_row.set_sensitive(False)

        def done(ok, message):
            self.full_charge_row.set_sensitive(True)
            if not ok:
                self.window.toast(message)
            self.update_extra()

        self.controller.set_full_charge_off(enabled, done)

    def _on_restore(self, switch, _pspec) -> None:
        if self._restore_syncing:
            return
        self.restore_row.set_sensitive(False)

        def done(ok, message):
            self.restore_row.set_sensitive(True)
            if not ok:
                self.window.toast(message)
            self.update_extra()

        self.controller.set_restore(switch.get_active(), done)

    def update_extra(self) -> None:
        c = self.controller
        for bat, rows in zip(c.batteries, self.health_rows, strict=False):
            def put(key, text, rows=rows):
                rows[key][1].set_label(text)

            if bat.health_percent is not None:
                put("health", f"{bat.health_percent:.1f}%")
                kind = {"good": "good", "fair": "warn", "poor": "bad"}.get(bat.health_rating, "muted")
                set_pill(rows["health_pill"], health_label(bat), kind)
            else:
                put("health", _("Not reported"))
                rows["health_pill"].set_visible(False)
            put("capacity", f"{bat.capacity}%" if bat.capacity is not None else "—")
            put("status", _(bat.status))
            put("full", f"{bat.energy_full_wh:.1f} Wh" if bat.energy_full_wh else "—")
            put("design", f"{bat.energy_design_wh:.1f} Wh" if bat.energy_design_wh else "—")
            put("cycles", str(bat.cycle_count) if bat.cycle_count is not None else _("Not reported"))
            put("power", f"{bat.power_w:.1f} W" if bat.power_w else "0 W")
            put("voltage", f"{bat.voltage_v:.2f} V" if bat.voltage_v else "—")
            remaining = format_duration(bat.hours_remaining)
            if remaining:
                put("time", (_("{time} until full") if bat.is_charging else _("{time} remaining")).format(time=remaining))
            else:
                put("time", "—")
            put("model", " ".join(x for x in (bat.manufacturer, bat.model) if x) or "—")
            put("technology", bat.technology or "—")
        if c.ac is None:
            self.adapter_label.set_label(_("Unknown"))
        else:
            self.adapter_label.set_label(_("Connected") if c.ac else _("Not connected"))
        if self.restore_switch is not None:
            self._restore_syncing = True
            self.restore_switch.set_active(bool(c.restore_enabled))
            self._restore_syncing = False
        if self.full_charge_switch is not None:
            self._full_charge_syncing = True
            self.full_charge_switch.set_active(bool(c.full_charge_off))
            self._full_charge_syncing = False


# ---------------------------------------------------------------------------
class PerformancePage(Page):
    page_id, title, icon = "performance", N_("Performance"), "power-profile-performance-symbolic"

    def build(self) -> None:
        c = self.controller
        if self.has("power.profile"):
            binding = self.keep(ChoiceGroupBinding(self, "power.profile"))
            self.add(binding.group)
        else:
            self.add(self.empty_group(_("Power mode"), _("No power mode interface was found.")))

        self.gpu_rows = {}
        if c.gpus:
            has_discrete = any(not g.integrated for g in c.gpus)
            group = Adw.PreferencesGroup(
                title=_("Graphics"),
                description=_("A sleeping discrete GPU uses almost no power. In GNOME, right-click an app and choose "
                              "“Launch using Discrete Graphics Card” to run it on the dedicated GPU.")
                if has_discrete else "")
            for gpu in c.gpus:
                row = Adw.ActionRow(title=gpu.name)
                row.add_prefix(Gtk.Image.new_from_icon_name("video-display-symbolic"))
                state = pill("", "muted")
                row.add_suffix(state)
                group.add(row)
                self.gpu_rows[gpu.address] = (row, state)
            self.add(group)

        if self.has("gpu.mode"):
            binding = self.keep(ChoiceGroupBinding(self, "gpu.mode"))
            self.add(binding.group)

        self.sensor_rows: dict[str, Gtk.Label] = {}
        self.sensor_group = Adw.PreferencesGroup(
            title=_("Temperatures and fans"),
            description=_("Read from the hardware monitors (hwmon) every 2 seconds while this window is open."))
        self.sensor_group.set_visible(False)
        self.add(self.sensor_group)
        self.update_sensors()

    def update_sensors(self) -> None:
        readings = self.controller.sensors
        self.sensor_group.set_visible(bool(readings))
        for reading in readings:
            label = self.sensor_rows.get(reading.label)
            if label is None:
                row = Adw.ActionRow(title=reading.label)
                row.add_prefix(Gtk.Image.new_from_icon_name(
                    "temperature-symbolic" if reading.unit == "°C" else "weather-windy-symbolic"))
                label = Gtk.Label(css_classes=["numeric"])
                row.add_suffix(label)
                self.sensor_group.add(row)
                self.sensor_rows[reading.label] = label
            label.set_label(reading.text())

    def update_extra(self) -> None:
        for gpu in self.controller.gpus:
            if gpu.address not in self.gpu_rows:
                continue
            row, state = self.gpu_rows[gpu.address]
            kind = _("Integrated") if gpu.integrated else _("Discrete")
            parts = [kind, gpu.driver or _("no driver")]
            telemetry = self.controller.telemetry.get(gpu.address)
            if telemetry:
                if telemetry.temperature_c is not None:
                    parts.append(f"{telemetry.temperature_c:.0f} °C")
                if telemetry.power_w is not None:
                    parts.append(f"{telemetry.power_w:.1f} W")
                if telemetry.utilization is not None:
                    parts.append(_("{pct:.0f}% busy").format(pct=telemetry.utilization))
            row.set_subtitle(" · ".join(parts))
            set_pill(state, *gpu_state(gpu, self.controller.ac))


# ---------------------------------------------------------------------------
class DevicesPage(Page):
    page_id, title, icon = "devices", N_("Devices"), "input-keyboard-symbolic"

    GROUPS = [
        (N_("Keyboard"), ["keyboard.fn_lock", "keyboard.backlight", "keyboard.fn_win_swap"]),
        (N_("Touchpad"), ["input.touchpad"]),
        (N_("Power and ports"), ["usb.always_on", "power.on_lid_open"]),
        (N_("Privacy"), ["camera.power", "privacy.block_recording", "audio.mic_mute"]),
        (N_("Cooling"), ["fan.mode", "fan.boost", "fan.cpu_boost", "fan.gpu_boost", *FAN_CURVE_IDS]),
    ]

    def build(self) -> None:
        shown = 0
        for title, ids in self.GROUPS:
            present = [fid for fid in ids if self.has(fid)]
            if not present:
                continue
            group = Adw.PreferencesGroup(title=_(title))
            for fid in present:
                self.keep(binding_for(self, fid, group))
            self.add(group)
            shown += 1
        if not shown:
            self.add(self.empty_group(_("Devices"), _("No device controls were found on this laptop.")))


# ---------------------------------------------------------------------------
def check_firmware():
    """Ask fwupd for available updates. Returns (installed, updates)."""
    if sysfs.is_fake():
        return True, []
    if not which("fwupdmgr"):
        return False, []
    try:
        proc = run(["fwupdmgr", "get-updates", "--json"], timeout=120, check=False)
    except CommandError:
        return True, []
    try:
        data = json.loads(proc.stdout or "{}")
    except ValueError:
        return True, []
    updates = []
    for device in data.get("Devices", []):
        releases = device.get("Releases") or []
        if releases:
            release = releases[0]
            updates.append((device.get("Name", "?"), device.get("Version", "?"), release.get("Version", "?"),
                            release.get("Summary", "")))
    return True, updates


BACKEND_STATUS = {"used": N_("Used"), "available, not used": N_("Available, not used"),
                  "not available": N_("Not available"), "disabled for this model": N_("Turned off for this model"),
                  "experimental, turned off": N_("Experimental, turned off in Settings")}


class SystemPage(Page):
    page_id, title, icon = "system", N_("System"), "preferences-system-details-symbolic"

    def _backend_group(self) -> Adw.PreferencesGroup:
        """SPEC.md §11.1: which backend serves each setting, and why the others do not."""
        group = Adw.PreferencesGroup(
            title=_("Backends"),
            description=_("Each setting uses the first backend that works: the laptop maker's plugin first, "
                          "then standard Linux interfaces."))
        for feature_id, rows in self.controller.explained.items():
            if not rows:
                continue
            candidates = registry.candidates(feature_id)
            title = _(candidates[0].title) if candidates else feature_id
            used = next((backend for backend, status in rows if status == "used"), None)
            expander = Adw.ExpanderRow(title=title, subtitle=used or _("Not available on this laptop"))
            for backend, status in rows:
                expander.add_row(Adw.ActionRow(title=backend, subtitle=_(BACKEND_STATUS.get(status, status))))
            group.add(expander)
        return group

    def build(self) -> None:
        dev, info = self.controller.device, self.controller.system
        group = Adw.PreferencesGroup(title=_("This device"))
        for title, value in (
            (_("Model"), dev.display_name), (_("Machine type"), dev.machine_type or "—"),
            (_("Manufacturer"), dev.vendor or "—"),
            (_("BIOS version"), dev.bios_version or "—"), (_("BIOS date"), dev.bios_date or "—"),
            (_("EC firmware"), dev.ec_version or "—"),
        ):
            group.add(info_row(title, value)[0])
        self.add(group)

        group = Adw.PreferencesGroup(title=_("Software"))
        desktop = " ".join(x for x in (info.desktop.replace(":", " / "), f"({info.session_type})" if info.session_type else "") if x)
        for title, value in (
            (_("Operating system"), info.os_name), (_("Kernel"), info.kernel), (_("Desktop"), desktop or "—"),
            (_("Processor"), _("{cpu} ({threads} threads)").format(cpu=info.cpu, threads=info.cpu_threads)),
            (_("Memory"), f"{info.memory_gib:.1f} GiB"),
        ):
            group.add(info_row(title, value)[0])
        drivers = Adw.ExpanderRow(title=_("Drivers in use"), subtitle=", ".join(info.modules) or _("None of the known drivers"))
        for name, description in info.modules.items():
            drivers.add_row(Adw.ActionRow(title=name, subtitle=description))
        group.add(drivers)
        self.add(group)

        self.fw_group = Adw.PreferencesGroup(
            title=_("Firmware updates"),
            description=_("Checked through fwupd and the LVFS. If your model is not listed there, get BIOS "
                          "updates from your laptop maker's support website."))
        self.fw_button = Gtk.Button(label=_("Check now"), valign=Gtk.Align.CENTER)
        self.fw_button.connect("clicked", self._on_check_firmware)
        self.fw_group.set_header_suffix(self.fw_button)
        self.fw_rows = []
        self.add(self.fw_group)

        self.add(self._backend_group())

        self.diag_group = Adw.PreferencesGroup(title=_("Diagnostics"))
        buttons = Gtk.Box(spacing=6)
        rerun = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text=_("Run again"), valign=Gtk.Align.CENTER)
        rerun.add_css_class("flat")
        rerun.connect("clicked", lambda *_a: self._run_diagnostics())
        copy = Gtk.Button(label=_("Copy report"), valign=Gtk.Align.CENTER)
        copy.connect("clicked", self._on_copy)
        buttons.append(rerun)
        buttons.append(copy)
        self.diag_group.set_header_suffix(buttons)
        self.diag_rows = []
        self.add(self.diag_group)
        self._run_diagnostics()

    def _clear(self, group, rows) -> None:
        for row in rows:
            group.remove(row)
        rows.clear()

    def _on_check_firmware(self, button) -> None:
        button.set_sensitive(False)
        button.set_label(_("Checking…"))

        def done(result, error):
            button.set_sensitive(True)
            button.set_label(_("Check now"))
            self._clear(self.fw_group, self.fw_rows)
            installed, updates = result if result else (True, [])
            if not installed:
                row = Adw.ActionRow(title=_("fwupd is not installed"), subtitle=_("Install the fwupd package to check for updates."))
            elif not updates:
                row = Adw.ActionRow(title=_("No firmware updates available"))
                row.add_prefix(Gtk.Image.new_from_icon_name("emblem-ok-symbolic"))
            else:
                row = None
                for name, current, new, summary in updates:
                    item = Adw.ActionRow(title=name, subtitle=_("{current} → {new}").format(current=current, new=new)
                                         + (f" · {summary}" if summary else ""))
                    item.add_prefix(Gtk.Image.new_from_icon_name("software-update-available-symbolic"))
                    self.fw_group.add(item)
                    self.fw_rows.append(item)
                hint = Adw.ActionRow(title=_("Install with GNOME Software, GNOME Firmware or: sudo fwupdmgr update"))
                self.fw_group.add(hint)
                self.fw_rows.append(hint)
            if row is not None:
                self.fw_group.add(row)
                self.fw_rows.append(row)

        run_in_thread(check_firmware, done)

    def _run_diagnostics(self) -> None:
        def done(checks, error):
            self._clear(self.diag_group, self.diag_rows)
            icons = {"ok": ("emblem-ok-symbolic", "check-icon"), "info": ("dialog-information-symbolic", "dim-label"),
                     "warn": ("dialog-warning-symbolic", "warn-icon"), "error": ("dialog-error-symbolic", "error-icon")}
            for check in checks or []:
                row = Adw.ActionRow(title=check.title, subtitle=check.detail)
                icon_name, css = icons[check.level]
                image = Gtk.Image.new_from_icon_name(icon_name)
                image.add_css_class(css)
                row.add_prefix(image)
                self.diag_group.add(row)
                self.diag_rows.append(row)

        run_in_thread(doctor.run_checks, done)

    def _on_copy(self, _button) -> None:
        def done(text, error):
            if text:
                Gdk.Display.get_default().get_clipboard().set(text)
                self.window.toast(_("Report copied to the clipboard."))

        run_in_thread(report.text, done)


# ---------------------------------------------------------------------------
class SettingsPage(Page):
    page_id, title, icon = "settings", N_("Settings"), "preferences-desktop-appearance-symbolic"

    SCHEMES = [("system", N_("Follow system")), ("light", N_("Light")), ("dark", N_("Dark"))]

    def build(self) -> None:
        app = self.window.get_application()
        self.prefs = app.prefs
        group = Adw.PreferencesGroup(title=_("Theme"), description=_("Pick a look. Full themes also set light or dark."))
        self.flow = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.SINGLE, homogeneous=True, max_children_per_line=5,
                                min_children_per_line=2, column_spacing=6, row_spacing=6)
        self.tiles = {}
        for theme in THEMES:
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            swatch = Gtk.Box()
            swatch.add_css_class("swatch")
            swatch.add_css_class(f"swatch-{theme.id}")
            box.append(swatch)
            box.append(Gtk.Label(label=_(theme.name)))
            child = Gtk.FlowBoxChild(child=box)
            child.add_css_class("theme-tile")
            self.flow.append(child)
            self.tiles[theme.id] = child
        self.flow.connect("child-activated", self._on_theme)
        group.add(self.flow)
        self.add(group)

        group = Adw.PreferencesGroup(title=_("Appearance"))
        self.scheme_row = Adw.ComboRow(title=_("Style"))
        self.scheme_row.set_model(Gtk.StringList.new([_(label) for _v, label in self.SCHEMES]))
        self.scheme_row.connect("notify::selected", self._on_scheme)
        group.add(self.scheme_row)
        self.add(group)

        group = Adw.PreferencesGroup(title=_("Language"))
        self.languages = list(LANGUAGES)
        self.lang_row = Adw.ComboRow(title=_("Interface language"), subtitle=_("English is the default."))
        self.lang_row.set_model(Gtk.StringList.new(list(LANGUAGES.values())))
        self.lang_row.connect("notify::selected", self._on_language)
        group.add(self.lang_row)
        self.add(group)

        from .app import autostart_path, set_autostart
        from .tray import Tray

        self._set_autostart = set_autostart
        group = Adw.PreferencesGroup(title=_("Run in the background"))
        has_tray = Tray.available()
        self.tray_row = Adw.ActionRow(
            title=_("Close to tray"),
            subtitle=_("Closing the window keeps the app in the tray. Right-click the tray icon and choose Quit to exit.")
            if has_tray else _("No tray found. On GNOME, turn on the AppIndicator extension; until then closing the "
                               "window quits the app."))
        self.tray_switch = Gtk.Switch(valign=Gtk.Align.CENTER, sensitive=has_tray)
        self.tray_row.add_suffix(self.tray_switch)
        self.tray_row.set_activatable_widget(self.tray_switch)
        self.tray_switch.connect("notify::active", self._on_tray)
        group.add(self.tray_row)
        self.autostart_row = Adw.ActionRow(title=_("Start at login"),
                                           subtitle=_("Starts hidden in the tray when you log in."))
        self.autostart_switch = Gtk.Switch(valign=Gtk.Align.CENTER)
        self.autostart_row.add_suffix(self.autostart_switch)
        self.autostart_row.set_activatable_widget(self.autostart_switch)
        self.autostart_switch.connect("notify::active", self._on_autostart)
        self._autostart_path = autostart_path
        group.add(self.autostart_row)
        self.add(group)

        group = Adw.PreferencesGroup(title=_("Advanced"))
        found = [_(feature.title) for feature in self.controller.experimental_features]
        self.experimental_row = Adw.ActionRow(
            title=_("Experimental features"),
            subtitle=(_("Settings of drivers that aren't part of the official kernel. On this laptop: {names}.")
                      .format(names=", ".join(found)) if found else
                      _("Settings of drivers that aren't part of the official kernel. This laptop has none.")))
        self.experimental_switch = Gtk.Switch(valign=Gtk.Align.CENTER)
        self.experimental_row.add_suffix(self.experimental_switch)
        self.experimental_row.set_activatable_widget(self.experimental_switch)
        self.experimental_switch.connect("notify::active", self._on_experimental)
        group.add(self.experimental_row)
        self.add(group)
        self.experimental_dialog = None

        group = Adw.PreferencesGroup(title=_("About"))
        group.add(Adw.ActionRow(title=_("Laptux is a community project"), subtitle=_(DISCLAIMER)))
        self.add(group)
        self._syncing = False

    def update_extra(self) -> None:
        self._syncing = True
        theme_id = self.prefs.get("theme", "system")
        if theme_id in self.tiles:
            self.flow.select_child(self.tiles[theme_id])
        forced = THEME_BY_ID.get(theme_id, THEME_BY_ID["system"]).scheme
        values = [v for v, _l in self.SCHEMES]
        scheme = forced or self.prefs.get("color_scheme", "system")
        self.scheme_row.set_selected(values.index(scheme) if scheme in values else 0)
        self.scheme_row.set_sensitive(forced is None)
        self.scheme_row.set_subtitle(_("Set by the selected theme") if forced else "")
        lang = active_language()
        self.lang_row.set_selected(self.languages.index(lang) if lang in self.languages else 0)
        self.tray_switch.set_active(self.tray_switch.get_sensitive() and self.prefs.get("close_to_tray", "on") == "on")
        self.autostart_switch.set_active(os.path.exists(self._autostart_path()))
        self.experimental_switch.set_active(registry.experimental())
        self._syncing = False

    def _save_and_apply(self) -> None:
        ui_prefs.save(self.prefs)
        self.window.get_application().themes.apply(self.prefs["theme"], self.prefs["color_scheme"])
        self.update_extra()

    def _on_theme(self, _flow, child) -> None:
        if self._syncing:
            return
        self.prefs["theme"] = THEMES[child.get_index()].id
        self._save_and_apply()

    def _on_scheme(self, row, _pspec) -> None:
        if self._syncing or row.get_selected() >= len(self.SCHEMES):
            return
        self.prefs["color_scheme"] = self.SCHEMES[row.get_selected()][0]
        self._save_and_apply()

    def _on_tray(self, switch, _pspec) -> None:
        if self._syncing:
            return
        self.prefs["close_to_tray"] = "on" if switch.get_active() else "off"
        ui_prefs.save(self.prefs)
        self.window.get_application().update_tray_setting()
        self.window.get_application().refresh_tray(force=True)

    def _on_autostart(self, switch, _pspec) -> None:
        if self._syncing:
            return
        try:
            self._set_autostart(switch.get_active())
        except OSError as exc:
            self.window.toast(str(exc))

    def _on_experimental(self, switch, _pspec) -> None:
        if self._syncing or switch.get_active() == registry.experimental():
            return
        if not switch.get_active():
            self.apply_experimental(False)
            return
        self._syncing = True
        switch.set_active(False)  # stays off until the warning is confirmed
        self._syncing = False
        self.experimental_dialog = self._experimental_warning()

    def _experimental_warning(self):
        """SPEC.md §11.5: a warning before experimental features turn on."""
        heading = _("Turn on experimental features?")
        body = _("These features use a driver that isn't part of the official kernel. They may be unstable on "
                 "some models. Turn them on only if you understand the risk.")
        legacy = not hasattr(Adw, "AlertDialog")  # libadwaita 1.4 only has the older MessageDialog
        dialog = Adw.MessageDialog.new(self.window, heading, body) if legacy else Adw.AlertDialog.new(heading, body)
        dialog.add_response("cancel", _("_Cancel"))
        dialog.add_response("enable", _("_Turn On"))
        dialog.set_response_appearance("enable", Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.set_default_response("cancel")
        dialog.set_close_response("cancel")
        dialog.connect("response", self._on_experimental_response)
        if not legacy:  # AdwDialog::closed, also when closed without an answer
            dialog.connect("closed", lambda *_a: setattr(self, "experimental_dialog", None))
        if legacy:
            dialog.present()
        else:
            dialog.present(self.window)
        return dialog

    def _on_experimental_response(self, _dialog, response) -> None:
        self.experimental_dialog = None
        if response == "enable":
            self.apply_experimental(True)

    def apply_experimental(self, enabled: bool) -> None:
        # Rebuild the window once this signal handler has returned (as for the language).
        GLib.idle_add(lambda: (self.window.get_application().set_experimental(enabled), False)[1])

    def _on_language(self, row, _pspec) -> None:
        if self._syncing or row.get_selected() >= len(self.languages):
            return
        code = self.languages[row.get_selected()]
        if code != active_language():
            # Rebuild the window in the new language once this signal handler has returned.
            GLib.idle_add(lambda: (self.window.get_application().switch_language(code), False)[1])


# ---------------------------------------------------------------------------
class BiosPage(Page):
    """BIOS settings of /sys/class/firmware-attributes, read-only (roadmap PK-X01)."""

    page_id, title, icon = "bios", N_("BIOS settings"), "application-x-firmware-symbolic"

    @classmethod
    def wanted(cls) -> bool:
        return bool(sysfs.glob(f"{firmware_attributes.FIRMWARE_ATTRIBUTES}/*"))

    def build(self) -> None:
        self.rows: list[tuple[Adw.ActionRow, firmware_attributes.FirmwareSetting]] = []
        self.groups: list[Adw.PreferencesGroup] = []
        self.group_rows: list[tuple[Adw.PreferencesGroup, list[Adw.ActionRow]]] = []
        top = Adw.PreferencesGroup(description=_("What the firmware shows to Linux. Laptux only reads these "
                                                 "settings; change them in the BIOS setup."))
        self.search = Gtk.SearchEntry(placeholder_text=_("Search BIOS settings"), hexpand=True)
        self.search.connect("search-changed", self._on_search)
        reload_button = Gtk.Button(icon_name="view-refresh-symbolic", valign=Gtk.Align.CENTER,
                                   tooltip_text=_("Read again"))
        reload_button.add_css_class("flat")
        reload_button.connect("clicked", lambda _b: self.load())
        box = Gtk.Box(spacing=6)
        box.append(self.search)
        box.append(reload_button)
        top.add(box)
        self.add(top)
        self.status = self.empty_group("", _("Reading BIOS settings…"))
        self.add(self.status)
        self.load()

    def load(self) -> None:
        # think-lmi answers every read through WMI: read in the background.
        run_in_thread(firmware_attributes.read_devices, self._show)

    def _show(self, devices, error) -> None:
        for group in [*self.groups, self.status]:
            self.remove(group)
        self.groups, self.rows, self.group_rows = [], [], []
        if error is not None or not devices:
            self.status = self.empty_group("", _("No BIOS settings could be read."))
            self.add(self.status)
            return
        hidden = sum(device.unreadable for device in devices)
        text = (_("{count} values only root may read. Run “sudo laptux bios” in a terminal to see them.")
                .format(count=hidden) if hidden else "")
        self.status = Adw.PreferencesGroup(description=text, visible=bool(text))
        self.add(self.status)
        for device in devices:
            source = " · ".join(part for part in (device.vendor, device.driver) if part)
            if device.name != device.driver:
                source = f"{source} ({device.name})"
            first = True
            for group_id in firmware_attributes.GROUP_ORDER:
                settings = [s for s in device.settings if s.group == group_id]
                if not settings:
                    continue
                group = Adw.PreferencesGroup(title=firmware_attributes.group_title(group_id),
                                             description=source if first else "")
                if first and device.pending_reboot:
                    group.set_header_suffix(pill(_("Restart pending"), "warn"))
                first = False
                rows = []
                for setting in settings:
                    detail = firmware_attributes.details(setting)
                    subtitle = detail if setting.display_name == setting.name else f"{setting.name} · {detail}"
                    value = (setting.label(setting.current) or "—") if setting.readable else _("Needs root")
                    row, _label = info_row(GLib.markup_escape_text(setting.display_name), value,
                                           GLib.markup_escape_text(subtitle))
                    group.add(row)
                    rows.append(row)
                    self.rows.append((row, setting))
                self.add(group)
                self.groups.append(group)
                self.group_rows.append((group, rows))
        self._on_search(self.search)

    def _on_search(self, entry) -> None:
        text = entry.get_text()
        for row, setting in self.rows:
            row.set_visible(firmware_attributes.matches(setting, text))
        for group, rows in self.group_rows:
            group.set_visible(any(row.get_visible() for row in rows))


PAGES = [DashboardPage, BatteryPage, PerformancePage, DevicesPage, SystemPage, BiosPage, SettingsPage]
