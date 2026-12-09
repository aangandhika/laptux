"""Application entry point: `laptux-gui [--demo] [--page NAME] ...`."""

from __future__ import annotations

import argparse
import os
import shutil
import sys

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gdk, Gio, Gtk  # noqa: E402

from .. import APP_ID, APP_NAME, HOMEPAGE, ISSUES, __version__  # noqa: E402
from ..core import demo, i18n, paths, registry  # noqa: E402
from ..core import prefs as ui_prefs  # noqa: E402

MIN_ADW_MINOR = 4


AUTOSTART_FILE = f"{APP_ID}.desktop"


def autostart_path() -> str:
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "autostart", AUTOSTART_FILE)


def set_autostart(enabled: bool) -> None:
    """Start hidden in the tray at login (XDG autostart entry in the user's config).

    The entry stays in the user's config after an uninstall (a package cannot remove it). TryExec makes session
    managers skip it then, as the XDG spec says; systemd's autostart generator already skips a missing Exec.
    """
    path = autostart_path()
    if not enabled:
        if os.path.exists(path):
            os.unlink(path)
        return
    command = shutil.which("laptux-gui") or os.path.join(paths.LIBEXECDIR, "laptux-gui")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("[Desktop Entry]\nType=Application\n"
                     f"Name={APP_NAME}\nIcon={APP_ID}\nTryExec={command}\nExec={command} --hidden\n"
                     "Terminal=false\nX-GNOME-Autostart-enabled=true\nNoDisplay=true\n")


class Application(Adw.Application):
    def __init__(self, start_page: str | None = None, theme: str | None = None, scheme: str | None = None,
                 hidden: bool = False):
        flags = getattr(Gio.ApplicationFlags, "DEFAULT_FLAGS", Gio.ApplicationFlags.FLAGS_NONE)
        super().__init__(application_id=APP_ID, flags=flags)
        self.start_page = start_page
        self.start_hidden = hidden
        self.prefs = ui_prefs.load()
        registry.set_experimental(self.prefs.get("experimental_features") is True)
        # Command-line overrides apply to this run only and are never saved.
        self.theme_override = theme
        self.scheme_override = scheme
        self.themes = None
        self.tray = None
        self.main_window = None
        self._tray_signature = None

    # -- tray ------------------------------------------------------------------
    def tray_active(self) -> bool:
        return self.tray is not None and self.tray.registered

    def update_tray_setting(self) -> None:
        from .tray import Tray

        wanted = self.prefs.get("close_to_tray", "on") == "on"
        if wanted and self.tray is None and Tray.available():
            self.tray = Tray(self)
            self.tray.start()
        elif not wanted and self.tray is not None:
            self.tray.stop()
            self.tray = None

    def controller(self):
        return self.main_window.controller if self.main_window is not None else None

    def refresh_tray(self, force: bool = False) -> None:
        """Rebuild the tray menu when what it shows has changed."""
        if self.tray is None:
            return
        c = self.controller()
        signature = None
        if c is not None:
            bat = c.batteries[0] if c.batteries else None
            signature = (bat.capacity if bat else None, bat.status if bat else None, c.ac,
                         c.values.get("battery.charge_mode"), c.values.get("power.profile"),
                         tuple(ch.value for ch in c.choices.get("power.profile", [])), i18n.active_language())
        if force or signature != self._tray_signature:
            self._tray_signature = signature
            self.tray.rebuild()

    def show_window(self) -> None:
        if self.main_window is None:
            self.activate()
            return
        self.main_window.set_visible(True)
        self.main_window.present()
        self.main_window.controller.refresh()

    def toggle_window(self) -> None:
        if self.main_window is not None and self.main_window.is_visible():
            self.main_window.set_visible(False)
        else:
            self.show_window()

    def refresh_now(self) -> None:
        if self.main_window is not None:
            self.main_window.controller.refresh()

    def quit_from_tray(self) -> None:
        ui_prefs.save(self.prefs)
        self.quit()

    def do_startup(self):
        Adw.Application.do_startup(self)
        from .themes import ThemeManager

        display = Gdk.Display.get_default()
        if os.path.isdir(paths.ICON_DIR):
            Gtk.IconTheme.get_for_display(display).add_search_path(paths.ICON_DIR)
        self.themes = ThemeManager()
        self.themes.apply(self.theme_override or self.prefs.get("theme", "system"),
                          self.scheme_override or self.prefs.get("color_scheme", "system"))

        about = Gio.SimpleAction.new("about", None)
        about.connect("activate", self._on_about)
        self.add_action(about)
        quit_action = Gio.SimpleAction.new("quit", None)
        quit_action.connect("activate", lambda *_a: self.quit_from_tray())
        self.add_action(quit_action)
        self.set_accels_for_action("app.quit", ["<Control>q"])
        self.update_tray_setting()

    def do_activate(self):
        from .window import MainWindow

        if self.main_window is None:
            self.main_window = MainWindow(self, self.start_page)
            if self.start_hidden and self.tray is not None:
                self.start_hidden = False
                return  # started at login: stay in the tray
        self.show_window()

    def do_shutdown(self):
        ui_prefs.save(self.prefs)
        if self.tray is not None:
            self.tray.stop()
        Adw.Application.do_shutdown(self)

    def switch_language(self, code: str) -> None:
        """Save the language and rebuild the window in it, without restarting."""
        self.prefs["language"] = code
        ui_prefs.save(self.prefs)
        apply_language(code)
        self.rebuild_window("settings")

    def set_experimental(self, enabled: bool) -> None:
        """Save the choice and detect the features again with or without the experimental ones."""
        self.prefs["experimental_features"] = bool(enabled)
        ui_prefs.save(self.prefs)
        registry.set_experimental(enabled)
        self.rebuild_window("settings")

    def rebuild_window(self, page: str) -> None:
        """Replace the main window with a freshly built one that shows `page`."""
        from .window import MainWindow

        old = self.main_window
        window = MainWindow(self, page)
        if old is not None:
            window.set_default_size(old.get_width(), old.get_height())
            if old.is_maximized():
                window.maximize()
        self.main_window = window
        window.present()
        if old is not None:
            old.shutdown()
            old.destroy()
        self.refresh_tray(force=True)

    def _on_about(self, *_args):
        from ..core.i18n import _
        from ..core.summary import DESCRIPTION, DISCLAIMER

        kwargs = dict(
            application_name=APP_NAME,
            application_icon=APP_ID,
            version=__version__,
            developer_name=_("Laptux contributors"),
            comments=_(DESCRIPTION) + "\n\n" + _(DISCLAIMER),
            license_type=Gtk.License.GPL_3_0,
            website=HOMEPAGE,
            issue_url=ISSUES,
        )
        if hasattr(Adw, "AboutDialog"):
            Adw.AboutDialog(**kwargs).present(self.props.active_window)
        else:
            Adw.AboutWindow(transient_for=self.props.active_window, **kwargs).present()


def apply_language(code: str | None) -> str:
    """Load translations and set the text direction (right-to-left for Arabic)."""
    used = i18n.setup(code)
    # Also lets GTK and libadwaita translate their own built-in texts when the system has them.
    os.environ["LANGUAGE"] = used
    Gtk.Widget.set_default_direction(Gtk.TextDirection.RTL if i18n.is_rtl(used) else Gtk.TextDirection.LTR)
    return used


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv if argv is None else argv)
    parser = argparse.ArgumentParser(prog="laptux-gui", description=f"{APP_NAME} {__version__}")
    parser.add_argument("--demo", action="store_true", help="use a simulated laptop instead of the real hardware")
    parser.add_argument("--demo-profile", metavar="NAME", choices=sorted(demo.PROFILES),
                        help="simulated laptop: " + ", ".join(demo.PROFILES))
    parser.add_argument("--demo-reset", action="store_true", help="rebuild the simulated laptop")
    parser.add_argument("--page", help="page to open: dashboard, battery, performance, devices, system, settings")
    parser.add_argument("--theme", help="override the theme for this run")
    parser.add_argument("--scheme", choices=["system", "light", "dark"], help="override light/dark for this run")
    parser.add_argument("--lang", help="interface language for this run: " + ", ".join(i18n.LANGUAGES))
    parser.add_argument("--hidden", action="store_true", help="start in the tray without opening the window")
    parser.add_argument("--version", action="version", version=f"laptux-gui {__version__}")
    args, gtk_args = parser.parse_known_args(argv[1:])

    apply_language(args.lang or ui_prefs.load().get("language") or i18n.DEFAULT_LANGUAGE)

    if Adw.get_major_version() == 1 and Adw.get_minor_version() < MIN_ADW_MINOR:
        print(f"laptux-gui needs libadwaita 1.{MIN_ADW_MINOR} or newer "
              f"(found 1.{Adw.get_minor_version()}). The command-line tool `laptux` still works.",
              file=sys.stderr)
        return 1

    if args.demo or args.demo_profile:
        demo.activate(args.demo_profile or demo.DEFAULT_PROFILE, reset=args.demo_reset)

    app = Application(start_page=args.page, theme=args.theme, scheme=args.scheme, hidden=args.hidden)
    if args.demo or args.demo_profile:
        app.set_application_id(APP_ID + ".Demo")
    return app.run([argv[0], *gtk_args])


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
