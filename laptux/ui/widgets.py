"""Rows and groups bound to hardware features."""

from __future__ import annotations

from gi.repository import Adw, GLib, Gtk

from ..backends.generic.battery import parse_thresholds
from ..core import curves
from ..core.features import CHOICE, CURVE, EXPERIMENTAL, TOGGLE
from ..core.i18n import _
from ..core.model import END_THRESHOLD, START_THRESHOLD


def experimental_badge(feature) -> Gtk.Label | None:
    """SPEC.md §11.5: an "Experimental" badge on settings of out-of-tree drivers."""
    if feature is None or feature.tier != EXPERIMENTAL:
        return None
    badge = pill(_("Experimental"), "warn")
    badge.set_tooltip_text(_("Uses a driver that isn't part of the official kernel."))
    return badge


class Binding:
    """Keeps one widget in sync with one feature."""

    def __init__(self, page, feature_id: str):
        self.page = page
        self.controller = page.controller
        self.feature_id = feature_id
        self._syncing = False

    @property
    def feature(self):
        return self.controller.features.get(self.feature_id)

    def sync(self) -> None:
        if self.feature_id in self.controller.busy:
            return
        self._syncing = True
        try:
            self._sync(self.controller.values.get(self.feature_id))
        finally:
            self._syncing = False

    def _sync(self, value) -> None:
        raise NotImplementedError

    def set_busy(self, busy: bool) -> None:
        for widget in self.widgets():
            widget.set_sensitive(not busy)

    def widgets(self) -> list[Gtk.Widget]:
        return []

    def apply(self, value) -> None:
        if self._syncing:
            return
        self.set_busy(True)
        feature = self.feature
        before = self.controller.values.get(self.feature_id)

        def done(ok, message):
            self.set_busy(False)
            if not ok:
                self.page.window.toast(message or _("Could not change this setting."))
            elif feature is not None and feature.needs_reboot:
                self.page.window.toast(_("Saved. Restart the computer to apply it."))
            elif feature is not None and feature.warning(value):
                self.page.window.toast(feature.warning(value))
            self.sync()
            self.page.window.on_value_changed(self.feature_id)
            if (ok and feature is not None and before is not None and feature.takes_away_pointer(value)
                    and not feature.takes_away_pointer(before)):
                KeepChangeDialog(self, before)

        self.controller.apply(self.feature_id, value, done)


#: SPEC.md §11.5: how long a change that may take away the pointer waits for "Keep" before it is undone.
KEEP_SECONDS = 15


class KeepChangeDialog:
    """Asks whether to keep a change that may leave the user without a pointer, such as a touchpad
    turned off on a laptop without a mouse, and puts the old value back after a countdown, like GNOME
    does after a display change. Enter, Escape and the countdown all undo it: only "Keep" keeps it."""

    def __init__(self, binding: Binding, before):
        self.binding, self.before = binding, before
        self.left = KEEP_SECONDS
        self.finished = False
        window = binding.page.window
        self.setting = _(binding.feature.title) if binding.feature is not None else ""
        heading = _("Keep this change?")
        legacy = not hasattr(Adw, "AlertDialog")  # libadwaita 1.4 only has the older MessageDialog
        self.dialog = (Adw.MessageDialog.new(window, heading, self._body()) if legacy
                       else Adw.AlertDialog.new(heading, self._body()))
        self.dialog.add_response("undo", _("_Undo"))
        self.dialog.add_response("keep", _("_Keep Change"))
        self.dialog.set_response_appearance("undo", Adw.ResponseAppearance.SUGGESTED)
        self.dialog.set_default_response("undo")
        self.dialog.set_close_response("undo")
        self.dialog.connect("response", lambda _dialog, response: self.finish(response, close=False))
        self.timer = GLib.timeout_add_seconds(1, self._tick)
        window.keep_change_dialog = self  # for tests; also keeps this object alive with the window
        if legacy:
            self.dialog.present()
        else:
            self.dialog.present(window)

    def _body(self) -> str:
        return _("{setting} is off now. If you can't point or click, press Esc or wait: it comes back on in "
                 "{seconds} s.").format(setting=self.setting, seconds=self.left)

    def _tick(self) -> bool:
        if self.finished:
            return False
        self.left -= 1
        if self.left <= 0:
            self.timer = 0
            self.finish("undo")
            return False
        self.dialog.set_body(self._body())
        return True

    def finish(self, response: str, close: bool = True) -> None:
        """Runs once, whichever comes first: an answer, Escape or the end of the countdown."""
        if self.finished:
            return
        self.finished = True
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = 0
        if close:
            if hasattr(self.dialog, "force_close"):
                self.dialog.force_close()
            else:
                self.dialog.close()
        if getattr(self.binding.page.window, "keep_change_dialog", None) is self:
            self.binding.page.window.keep_change_dialog = None
        if response != "keep":
            self.binding.apply(self.before)


class SwitchBinding(Binding):
    """An Adw.SwitchRow-like row (implemented with ActionRow + Gtk.Switch for libadwaita 1.4 compatibility)."""

    def __init__(self, page, feature_id: str, title: str | None = None, subtitle: str | None = None,
                 on_value=True, off_value=False):
        super().__init__(page, feature_id)
        feature = self.feature
        self.on_value, self.off_value = on_value, off_value
        self.row = Adw.ActionRow(title=title or _(feature.title), subtitle=subtitle if subtitle is not None
                                 else _(feature.subtitle))
        self.switch = Gtk.Switch(valign=Gtk.Align.CENTER)
        badge = experimental_badge(feature)
        if badge is not None:
            self.row.add_suffix(badge)
        self.row.add_suffix(self.switch)
        self.row.set_activatable_widget(self.switch)
        self.switch.connect("notify::active", self._on_toggle)
        self.sync()

    def widgets(self):
        return [self.row]

    def _sync(self, value) -> None:
        self.switch.set_active(value == self.on_value)

    def _on_toggle(self, switch, _pspec) -> None:
        if not self._syncing:
            self.apply(self.on_value if switch.get_active() else self.off_value)


class ChoiceGroupBinding(Binding):
    """A preferences group of radio rows, one per choice (with descriptions)."""

    def __init__(self, page, feature_id: str, group: Adw.PreferencesGroup | None = None):
        super().__init__(page, feature_id)
        feature = self.feature
        if group is None:
            group = Adw.PreferencesGroup(title=_(feature.title), description=_(feature.subtitle))
            badge = experimental_badge(feature)
            if badge is not None:
                group.set_header_suffix(badge)
        self.group = group
        self.checks: dict[str, Gtk.CheckButton] = {}
        self.rows = []
        leader = None
        for choice in self.controller.choices.get(feature_id) or feature.choices():
            row = Adw.ActionRow(title=_(choice.label), subtitle=_(choice.description) if choice.description else "")
            check = Gtk.CheckButton(valign=Gtk.Align.CENTER)
            if leader is None:
                leader = check
            else:
                check.set_group(leader)
            row.add_prefix(check)
            row.set_activatable_widget(check)
            check.connect("toggled", self._on_toggled, choice.value)
            self.group.add(row)
            self.checks[choice.value] = check
            self.rows.append(row)
        self.sync()

    def widgets(self):
        return self.rows

    def _sync(self, value) -> None:
        check = self.checks.get(value)
        if check is not None:
            check.set_active(True)
        else:
            for check in self.checks.values():
                check.set_active(False)

    def _on_toggled(self, check, value) -> None:
        if check.get_active() and not self._syncing:
            if self.controller.values.get(self.feature_id) != value:
                self.apply(value)


class ComboBinding(Binding):
    def __init__(self, page, feature_id: str, title: str | None = None, subtitle: str | None = None):
        super().__init__(page, feature_id)
        feature = self.feature
        self.values = [c.value for c in (self.controller.choices.get(feature_id) or feature.choices())]
        labels = [_(c.label) for c in (self.controller.choices.get(feature_id) or feature.choices())]
        self.row = Adw.ComboRow(title=title or _(feature.title),
                                subtitle=subtitle if subtitle is not None else _(feature.subtitle))
        self.row.set_model(Gtk.StringList.new(labels))
        badge = experimental_badge(feature)
        if badge is not None:
            self.row.add_suffix(badge)
        self.row.connect("notify::selected", self._on_selected)
        self.sync()

    def widgets(self):
        return [self.row]

    def _sync(self, value) -> None:
        if value in self.values:
            self.row.set_selected(self.values.index(value))

    def _on_selected(self, row, _pspec) -> None:
        index = row.get_selected()
        if self._syncing or index < 0 or index >= len(self.values):
            return
        value = self.values[index]
        if self.controller.values.get(self.feature_id) != value:
            self.apply(value)


class ThresholdBinding(Binding):
    """The start and stop charge thresholds: two features, edited and applied together."""

    def __init__(self, page, group: Adw.PreferencesGroup):
        super().__init__(page, END_THRESHOLD)
        self.has_start = START_THRESHOLD in self.controller.features
        self.start_row = None
        if self.has_start:
            self.start_row = Adw.SpinRow.new_with_range(0, 99, 1)
            self.start_row.set_title(_("Start charging below"))
            self.start_row.set_subtitle(_("Percent"))
            group.add(self.start_row)
        end = self.controller.features[END_THRESHOLD]
        low, high, _step = end.bounds()  # some backends take a narrower range (asusd: 20-100)
        self.end_row = Adw.SpinRow.new_with_range(max(low, 1), high, 1)
        self.end_row.set_title(_("Stop charging at"))
        self.end_row.set_subtitle(_(end.subtitle) if end.subtitle else _("Percent"))  # vendor wording, if any
        group.add(self.end_row)

        presets_row = Adw.ActionRow(title=_("Presets"))
        box = Gtk.Box(spacing=6, valign=Gtk.Align.CENTER)
        presets = ([(_("Longest lifespan"), 50, 60), (_("Balanced"), 75, 80), (_("Full capacity"), 95, 100)]
                   if self.has_start else
                   [(_("Longest lifespan"), None, 60), (_("Balanced"), None, 80), (_("Full capacity"), None, 100)])
        for label, start, end in presets:
            button = Gtk.Button(label=label)
            button.connect("clicked", self._on_preset, start, end)
            box.append(button)
        presets_row.add_suffix(box)
        group.add(presets_row)

        self.apply_row = Adw.ActionRow(title=_("Apply thresholds"))
        self.apply_button = Gtk.Button(label=_("Apply"), valign=Gtk.Align.CENTER)
        self.apply_button.add_css_class("suggested-action")
        self.apply_button.connect("clicked", self._on_apply)
        self.apply_row.add_suffix(self.apply_button)
        group.add(self.apply_row)
        self._presets_row = presets_row
        self.sync()

    def widgets(self):
        return [w for w in (self.start_row, self.end_row, self._presets_row, self.apply_row) if w]

    def sync(self) -> None:
        if {START_THRESHOLD, END_THRESHOLD} & self.controller.busy:
            return
        self._syncing = True
        try:
            values = self.controller.values
            self._sync((values.get(START_THRESHOLD), values.get(END_THRESHOLD)))
        finally:
            self._syncing = False

    def _sync(self, value) -> None:
        start, end = value
        if self.start_row is not None and start is not None:
            self.start_row.set_value(start)
        if end is not None:
            self.end_row.set_value(end)

    def _on_preset(self, _button, start, end) -> None:
        if self.start_row is not None and start is not None:
            self.start_row.set_value(start)
        self.end_row.set_value(end)

    def _on_apply(self, _button) -> None:
        end = int(self.end_row.get_value())
        start = int(self.start_row.get_value()) if self.start_row is not None else None
        try:
            values = parse_thresholds((start, end) if start is not None else (end,), self.has_start,
                                      self.controller.values.get(START_THRESHOLD))
        except ValueError as exc:
            self.page.window.toast(str(exc))
            return
        self.set_busy(True)

        def done(ok, message):
            self.set_busy(False)
            if not ok:
                self.page.window.toast(message or _("Could not change this setting."))
            self.sync()
            self.page.window.on_value_changed(END_THRESHOLD)

        self.controller.apply_many(values, done)


FAN_BOOST_IDS = ("fan.cpu_boost", "fan.gpu_boost")


class FanBoostBinding(Binding):
    """The boost of each fan role (percent): edited together and applied at once, with one password prompt."""

    def __init__(self, page, group: Adw.PreferencesGroup):
        self.ids = [fid for fid in FAN_BOOST_IDS if fid in page.controller.features]
        super().__init__(page, self.ids[0])
        self.rows: dict[str, Adw.SpinRow] = {}
        for fid in self.ids:
            feature = self.controller.features[fid]
            low, high, step = feature.bounds()
            row = Adw.SpinRow.new_with_range(low, high, step)
            row.set_title(_(feature.title))
            row.set_subtitle(_(feature.subtitle))
            group.add(row)
            self.rows[fid] = row

        self.presets_row = Adw.ActionRow(title=_("Presets"))
        box = Gtk.Box(spacing=6, valign=Gtk.Align.CENTER)
        for label, value in ((_("Off"), 0), (_("Medium"), 50), (_("Full speed"), 100)):
            button = Gtk.Button(label=label)
            button.connect("clicked", self._on_preset, value)
            box.append(button)
        self.presets_row.add_suffix(box)
        group.add(self.presets_row)

        self.apply_row = Adw.ActionRow(title=_("Apply fan boost"))
        self.apply_button = Gtk.Button(label=_("Apply"), valign=Gtk.Align.CENTER)
        self.apply_button.add_css_class("suggested-action")
        self.apply_button.connect("clicked", self._on_apply)
        self.apply_row.add_suffix(self.apply_button)
        group.add(self.apply_row)
        self.sync()

    def widgets(self):
        return [*self.rows.values(), self.presets_row, self.apply_row]

    def sync(self) -> None:
        if set(self.ids) & self.controller.busy:
            return
        self._syncing = True
        try:
            for fid, row in self.rows.items():
                value = self.controller.values.get(fid)
                if value is not None:
                    row.set_value(value)
        finally:
            self._syncing = False

    def _on_preset(self, _button, value) -> None:
        for row in self.rows.values():
            row.set_value(value)

    def _on_apply(self, _button) -> None:
        values = {fid: int(row.get_value()) for fid, row in self.rows.items()}
        self.set_busy(True)

        def done(ok, message):
            self.set_busy(False)
            if not ok:
                self.page.window.toast(message or _("Could not change this setting."))
            self.sync()
            for fid in self.ids:
                self.page.window.on_value_changed(fid)

        self.controller.apply_many(values, done)


class CurveStateBinding(Binding):
    """Which fan curve runs (the firmware's or a custom one, with its points), kept up to date.

    Read-only: the curve editor is roadmap package PK-X05. Until then curves are set with `laptux set`.
    """

    def __init__(self, page, feature_id: str):
        super().__init__(page, feature_id)
        feature = self.feature
        self.row = Adw.ActionRow(title=_(feature.title), subtitle=_(feature.subtitle))
        self.row.set_subtitle_lines(3)
        badge = experimental_badge(feature)
        if badge is not None:
            self.row.add_suffix(badge)
        self.state = pill("", "muted")
        self.row.add_suffix(self.state)
        self.sync()

    def widgets(self):
        return [self.row]

    def _sync(self, value) -> None:
        set_pill(self.state, curves.describe(value), "muted" if value is None or value.firmware else "accent")
        points = curves.summary(value)
        self.row.set_subtitle(points or _(self.feature.subtitle))


def profile_icon(value: str) -> str:
    if value in ("low-power", "quiet", "power-saver", "cool", "eco"):
        return "power-profile-power-saver-symbolic"
    if value in ("performance", "balanced-performance", "max-power", "sport", "turbo"):
        return "power-profile-performance-symbolic"
    return "power-profile-balanced-symbolic"


class ModeButtonsBinding(Binding):
    """Linked toggle buttons, like the Fn+Q mode selector in Vantage."""

    def __init__(self, page, feature_id: str):
        super().__init__(page, feature_id)
        choices = self.controller.choices.get(feature_id) or self.feature.choices()
        if len(choices) <= 3:
            # One row of linked buttons, like the Fn+Q selector.
            self.box = Gtk.Box(homogeneous=True)
            self.box.add_css_class("linked")
            add = self.box.append
        else:
            # Four or more modes (e.g. Legion with max-power): wrap them.
            self.box = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True,
                                   max_children_per_line=3, min_children_per_line=1,
                                   column_spacing=6, row_spacing=6)
            add = self.box.append
        self.box.add_css_class("mode-buttons")
        self.description = Gtk.Label(xalign=0, wrap=True)
        self.description.add_css_class("dim-label")
        self.buttons: dict[str, Gtk.ToggleButton] = {}
        self.texts = {}
        leader = None
        for choice in choices:
            button = Gtk.ToggleButton()
            content = Adw.ButtonContent(icon_name=profile_icon(choice.value), label=_(choice.label))
            if hasattr(content, "set_can_shrink"):  # libadwaita 1.4+: ellipsize instead of forcing width
                content.set_can_shrink(True)
            button.set_child(content)
            button.set_tooltip_text(_(choice.label))
            if leader is None:
                leader = button
            else:
                button.set_group(leader)
            button.connect("toggled", self._on_toggled, choice.value)
            add(button)
            self.buttons[choice.value] = button
            self.texts[choice.value] = _(choice.description)
        self.sync()

    def widgets(self):
        return [self.box]

    def _sync(self, value) -> None:
        button = self.buttons.get(value)
        if button is not None:
            button.set_active(True)
            self.description.set_label(self.texts.get(value, ""))
            return
        # A state the firmware reports but that cannot be chosen here, such as "custom".
        for other in self.buttons.values():
            other.set_active(False)
        feature = self.feature
        self.description.set_label("" if value is None or feature is None else
                                   _("Current mode: {mode}").format(mode=feature.describe_value(value)))

    def _on_toggled(self, button, value) -> None:
        if button.get_active() and not self._syncing and self.controller.values.get(self.feature_id) != value:
            self.description.set_label(self.texts.get(value, ""))
            self.apply(value)


def info_row(title: str, value: str = "", subtitle: str = "") -> tuple[Adw.ActionRow, Gtk.Label]:
    row = Adw.ActionRow(title=title, subtitle=subtitle)
    label = Gtk.Label(label=value, xalign=1, wrap=True, selectable=True, max_width_chars=40,
                      justify=Gtk.Justification.RIGHT)
    if hasattr(label, "set_natural_wrap_mode"):  # GTK 4.6+: only wrap when there is no room
        label.set_natural_wrap_mode(Gtk.NaturalWrapMode.NONE)
    label.add_css_class("dim-label")
    row.add_suffix(label)
    return row, label


def pill(text: str, kind: str = "accent") -> Gtk.Label:
    label = Gtk.Label(label=text, valign=Gtk.Align.CENTER)
    label.add_css_class("pill")
    label.add_css_class(kind)
    return label


def set_pill(label: Gtk.Label, text: str, kind: str) -> None:
    label.set_label(text)
    for css in ("accent", "good", "warn", "bad", "muted"):
        label.remove_css_class(css)
    label.add_css_class(kind)


def binding_for(page, feature_id: str, group: Adw.PreferencesGroup):
    """Pick a sensible widget for a feature and add it to `group`."""
    feature = page.controller.features[feature_id]
    if feature.kind == TOGGLE:
        binding = SwitchBinding(page, feature_id)
        group.add(binding.row)
    elif feature.kind == CHOICE:
        binding = ComboBinding(page, feature_id)
        group.add(binding.row)
    elif feature.kind == CURVE:
        binding = CurveStateBinding(page, feature_id)
        group.add(binding.row)
    elif feature_id == END_THRESHOLD:
        binding = ThresholdBinding(page, group)
    elif feature_id in FAN_BOOST_IDS:
        present = [fid for fid in FAN_BOOST_IDS if fid in page.controller.features]
        if feature_id != present[0]:
            return None  # the first fan role's binding edits them all
        binding = FanBoostBinding(page, group)
    else:
        return None
    return binding


def idle(func, *args):
    GLib.idle_add(lambda: (func(*args), False)[1])
