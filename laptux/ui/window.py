"""Main window: sidebar navigation + pages."""

from __future__ import annotations

from gi.repository import Adw, Gio, GLib, Gtk

from .. import APP_ID, APP_NAME
from ..core import prefs as ui_prefs
from ..core import sysfs
from ..core.i18n import _
from .controller import Controller
from .pages import PAGES

REFRESH_SECONDS = 3
SENSOR_SECONDS = 2  # SPEC.md §11.1: sensors every 2 s while the window is visible
HIDDEN_REFRESH_EVERY = 10  # ticks: every 30 s while only the tray icon is shown


class MainWindow(Adw.ApplicationWindow):
    def __init__(self, app, start_page: str | None = None):
        super().__init__(application=app, title=APP_NAME, icon_name=APP_ID)
        self.set_default_size(1040, 760)
        self.set_size_request(360, 480)
        self.start_page = start_page or app.prefs.get("last_page") or "dashboard"
        self.controller = Controller()
        self.pages = {}
        #: The open "Keep this change?" countdown (widgets.KeepChangeDialog), if any.
        self.keep_change_dialog = None

        self.toasts = Adw.ToastOverlay()
        self.split = Adw.NavigationSplitView(min_sidebar_width=220, max_sidebar_width=280)

        # Sidebar
        self.sidebar_list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE)
        self.sidebar_list.add_css_class("navigation-sidebar")
        self.sidebar_list.connect("row-selected", self._on_row_selected)
        sidebar_header = Adw.HeaderBar()
        sidebar_header.set_title_widget(Adw.WindowTitle(title=APP_NAME, subtitle=""))
        sidebar_view = Adw.ToolbarView()
        sidebar_view.add_top_bar(sidebar_header)
        sidebar_view.set_content(Gtk.ScrolledWindow(child=self.sidebar_list, hscrollbar_policy=Gtk.PolicyType.NEVER))
        self.split.set_sidebar(Adw.NavigationPage(title=APP_NAME, child=sidebar_view))

        # Content
        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE)
        spinner = Gtk.Spinner(spinning=True, width_request=32, height_request=32,
                              halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
        self.stack.add_named(spinner, "loading")
        content_header = Adw.HeaderBar()
        refresh = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text=_("Refresh"))
        refresh.connect("clicked", lambda *_a: self.controller.refresh(full=True))
        content_header.pack_start(refresh)
        menu = Gio.Menu()
        menu.append(_("Refresh"), "win.refresh")
        menu.append(_("About Laptux"), "app.about")
        content_header.pack_end(Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=menu,
                                               tooltip_text=_("Main menu")))
        content_view = Adw.ToolbarView()
        content_view.add_top_bar(content_header)
        if sysfs.is_fake():
            banner = Adw.Banner(title=_("Demo mode: a simulated laptop. Nothing on this computer is changed."),
                                revealed=True)
            content_view.add_top_bar(banner)
        content_view.set_content(self.stack)
        self.content_page = Adw.NavigationPage(title=_("Loading…"), child=content_view)
        self.split.set_content(self.content_page)

        breakpoint = Adw.Breakpoint.new(Adw.BreakpointCondition.parse("max-width: 680sp"))
        breakpoint.add_setter(self.split, "collapsed", True)
        self.add_breakpoint(breakpoint)

        self.toasts.set_child(self.split)
        self.set_content(self.toasts)

        action = Gio.SimpleAction.new("refresh", None)
        action.connect("activate", lambda *_a: self.controller.refresh(full=True))
        self.add_action(action)
        app.set_accels_for_action("win.refresh", ["F5", "<Control>r"])

        self.connect("notify::visible", lambda *_a: self.is_visible() and self.pages and self._on_refreshed(self.controller))
        self.controller.connect("detected", self._on_detected)
        self.controller.connect("refreshed", self._on_refreshed)
        self.controller.connect("sensors", self._on_sensors)
        self.controller.detect()
        self._ticks = 0
        self._closed = False
        self._timer = GLib.timeout_add_seconds(REFRESH_SECONDS, self._tick)
        self._sensor_timer = GLib.timeout_add_seconds(SENSOR_SECONDS, self._sensor_tick)
        self.controller.refresh_sensors()
        self.connect("close-request", self._on_close)

    # -- lifecycle -----------------------------------------------------------
    def _on_detected(self, _controller) -> None:
        if self._closed:
            return
        for page_class in PAGES:
            if not page_class.wanted():
                continue
            page = page_class(self)
            self.pages[page.page_id] = page
            scrolled_title = _(page.title)
            self.stack.add_titled(page, page.page_id, scrolled_title)
            row = Gtk.ListBoxRow()
            box = Gtk.Box(spacing=12, margin_top=6, margin_bottom=6, margin_start=6, margin_end=6)
            box.append(Gtk.Image.new_from_icon_name(page.icon))
            box.append(Gtk.Label(label=scrolled_title, xalign=0))
            row.set_child(box)
            self.sidebar_list.append(row)
        self.show_page(self.start_page if self.start_page in self.pages else "dashboard")
        self.get_application().refresh_tray(force=True)

    def show_page(self, page_id: str) -> None:
        index = list(self.pages).index(page_id)
        self.sidebar_list.select_row(self.sidebar_list.get_row_at_index(index))

    def _on_row_selected(self, _listbox, row) -> None:
        if row is None:
            return
        page_id = list(self.pages)[row.get_index()]
        self.stack.set_visible_child_name(page_id)
        self.controller.want_telemetry = page_id == "performance"
        self.content_page.set_title(_(self.pages[page_id].title))
        self.split.set_show_content(True)
        app = self.get_application()
        app.prefs["last_page"] = page_id

    def _tick(self) -> bool:
        if self._closed:
            return False
        self._ticks += 1
        if self.is_visible():
            self.controller.refresh()
        elif self.get_application().tray is not None and self._ticks % HIDDEN_REFRESH_EVERY == 0:
            self.controller.refresh()  # keep the tray menu reasonably fresh, but rarely
        return True

    def _sensor_tick(self) -> bool:
        if self._closed:
            return False
        if self.is_visible():  # stops while the window is hidden in the tray
            self.controller.refresh_sensors()
        return True

    def _on_sensors(self, _controller) -> None:
        if self._closed or not self.is_visible():
            return
        for page in self.pages.values():
            update = getattr(page, "update_sensors", None)
            if update is not None:
                update()

    def _on_refreshed(self, _controller) -> None:
        if self._closed:
            return
        if self.is_visible():
            for page in self.pages.values():
                page.update()
        self.get_application().refresh_tray()

    def _on_close(self, *_args) -> bool:
        app = self.get_application()
        ui_prefs.save(app.prefs)
        if app.tray_active() and app.prefs.get("close_to_tray", "on") == "on":
            self.set_visible(False)  # keep running in the tray; Quit is in the tray menu
            return True
        self.shutdown()
        return False

    def shutdown(self) -> None:
        self._closed = True
        if self._timer:
            GLib.source_remove(self._timer)
            self._timer = 0
        if self._sensor_timer:
            GLib.source_remove(self._sensor_timer)
            self._sensor_timer = 0

    # -- used by pages ------------------------------------------------------
    def toast(self, message: str) -> None:
        self.toasts.add_toast(Adw.Toast(title=GLib.markup_escape_text(message), timeout=4))

    def on_value_changed(self, feature_id: str) -> None:
        for page in self.pages.values():
            for binding in page.bindings:
                if binding.feature_id == feature_id:
                    binding.sync()
            page.update_extra()
