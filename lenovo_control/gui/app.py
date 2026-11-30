"""Application entry point: `lenovo-control [--demo] [--page NAME] ...`."""

from __future__ import annotations

import argparse
import os
import sys

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gdk, Gio, Gtk  # noqa: E402

from .. import APP_ID, APP_NAME, __version__, demo, i18n, paths  # noqa: E402
from . import prefs as ui_prefs  # noqa: E402

MIN_ADW_MINOR = 4


class Application(Adw.Application):
    def __init__(self, start_page: str | None = None, theme: str | None = None, scheme: str | None = None):
        flags = getattr(Gio.ApplicationFlags, "DEFAULT_FLAGS", Gio.ApplicationFlags.FLAGS_NONE)
        super().__init__(application_id=APP_ID, flags=flags)
        self.start_page = start_page
        self.prefs = ui_prefs.load()
        # Command-line overrides apply to this run only and are never saved.
        self.theme_override = theme
        self.scheme_override = scheme
        self.themes = None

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
        quit_action.connect("activate", lambda *_a: self.quit())
        self.add_action(quit_action)
        self.set_accels_for_action("app.quit", ["<Control>q"])

    def do_activate(self):
        from .window import MainWindow

        window = self.props.active_window or MainWindow(self, self.start_page)
        window.present()

    def _on_about(self, *_args):
        from ..i18n import _

        kwargs = dict(
            application_name=APP_NAME,
            application_icon=APP_ID,
            version=__version__,
            developer_name=_("Lenovo Control contributors"),
            comments=_("Battery, power and device settings for Lenovo laptops on Linux. "
                       "Not affiliated with Lenovo."),
            license_type=Gtk.License.GPL_3_0,
        )
        if hasattr(Adw, "AboutDialog"):
            Adw.AboutDialog(**kwargs).present(self.props.active_window)
        else:
            Adw.AboutWindow(transient_for=self.props.active_window, **kwargs).present()


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv if argv is None else argv)
    parser = argparse.ArgumentParser(prog="lenovo-control", description=f"{APP_NAME} {__version__}")
    parser.add_argument("--demo", action="store_true", help="use a simulated laptop instead of the real hardware")
    parser.add_argument("--demo-profile", metavar="NAME", choices=sorted(demo.PROFILES),
                        help="simulated laptop: " + ", ".join(demo.PROFILES))
    parser.add_argument("--demo-reset", action="store_true", help="rebuild the simulated laptop")
    parser.add_argument("--page", help="page to open: dashboard, battery, performance, devices, system, settings")
    parser.add_argument("--theme", help="override the theme for this run")
    parser.add_argument("--scheme", choices=["system", "light", "dark"], help="override light/dark for this run")
    parser.add_argument("--lang", help="interface language for this run (en, id)")
    parser.add_argument("--version", action="version", version=f"lenovo-control {__version__}")
    args, gtk_args = parser.parse_known_args(argv[1:])

    language = args.lang or ui_prefs.load().get("language", "system")
    i18n.setup(language)

    if Adw.get_major_version() == 1 and Adw.get_minor_version() < MIN_ADW_MINOR:
        print(f"lenovo-control needs libadwaita 1.{MIN_ADW_MINOR} or newer "
              f"(found 1.{Adw.get_minor_version()}). The command-line tool `lenovoctl` still works.",
              file=sys.stderr)
        return 1

    if args.demo or args.demo_profile:
        demo.activate(args.demo_profile or demo.DEFAULT_PROFILE, reset=args.demo_reset)

    app = Application(start_page=args.page, theme=args.theme, scheme=args.scheme)
    if args.demo or args.demo_profile:
        app.set_application_id(APP_ID + ".Demo")
    return app.run([argv[0], *gtk_args])


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
