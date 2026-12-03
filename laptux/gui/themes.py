"""Selectable color themes.

Accent themes only change the accent color and follow the light/dark choice.
Full themes also recolor the window, cards and sidebar and fix the scheme.

libadwaita 1.6+ is styled through CSS variables (`--accent-bg-color`);
older versions through named colors (`@define-color accent_bg_color`). Both
are generated here so the themes work on Ubuntu 24.04 as well as 26.04.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from gi.repository import Adw, Gdk, Gtk

from ..core.i18n import N_


@dataclass(frozen=True)
class Theme:
    id: str
    name: str
    accent: str | None = None
    scheme: str | None = None  # None = follow the user's choice, "dark" / "light" = forced
    palette: dict = field(default_factory=dict)


THEMES = [
    Theme("system", N_("System")),
    Theme("crimson", N_("Crimson"), "#e01b24"),
    Theme("ocean", N_("Ocean"), "#1c71d8"),
    Theme("forest", N_("Forest"), "#26a269"),
    Theme("sunset", N_("Sunset"), "#e66100"),
    Theme("midnight", N_("Midnight"), "#33c7de", "dark",
          {"window": "#0e1116", "view": "#151a21", "card": "#1a2029", "headerbar": "#0e1116",
           "sidebar": "#0a0d11", "fg": "#e6edf3", "accent_fg": "#05181c"}),
    Theme("nord", "Nord", "#88c0d0", "dark",
          {"window": "#2e3440", "view": "#3b4252", "card": "#3b4252", "headerbar": "#2e3440",
           "sidebar": "#292e39", "fg": "#eceff4", "accent_fg": "#2e3440"}),
    Theme("dracula", "Dracula", "#bd93f9", "dark",
          {"window": "#282a36", "view": "#21222c", "card": "#343746", "headerbar": "#282a36",
           "sidebar": "#21222c", "fg": "#f8f8f2", "accent_fg": "#282a36"}),
    Theme("latte", N_("Latte"), "#8839ef", "light",
          {"window": "#eff1f5", "view": "#ffffff", "card": "#ffffff", "headerbar": "#e6e9ef",
           "sidebar": "#e6e9ef", "fg": "#4c4f69", "accent_fg": "#ffffff"}),
]
THEME_BY_ID = {t.id: t for t in THEMES}


def adw_minor() -> int:
    return Adw.get_minor_version() if Adw.get_major_version() == 1 else 99


def uses_css_variables() -> bool:
    return adw_minor() >= 6


def _rgb(hex_color: str) -> tuple[int, int, int]:
    value = hex_color.lstrip("#")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def _hex(rgb) -> str:
    return "#" + "".join(f"{max(0, min(255, round(c))):02x}" for c in rgb)


def mix(color: str, other: str, amount: float) -> str:
    a, b = _rgb(color), _rgb(other)
    return _hex(tuple(x + (y - x) * amount for x, y in zip(a, b, strict=False)))


def readable_on(color: str) -> str:
    r, g, b = (c / 255 for c in _rgb(color))
    luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return "#1e1e1e" if luminance > 0.6 else "#ffffff"


def theme_colors(theme: Theme, dark: bool) -> dict[str, str]:
    """Named colors (libadwaita names without the _color suffix) for this theme."""
    if not theme.accent:
        return {}
    pal = theme.palette
    accent_fg = pal.get("accent_fg") or readable_on(theme.accent)
    accent_text = mix(theme.accent, "#ffffff", 0.25) if dark else mix(theme.accent, "#000000", 0.18)
    colors = {"accent_bg": theme.accent, "accent_fg": accent_fg, "accent": accent_text}
    if pal:
        fg = pal["fg"]
        colors.update({
            "window_bg": pal["window"], "window_fg": fg,
            "view_bg": pal["view"], "view_fg": fg,
            "headerbar_bg": pal["headerbar"], "headerbar_fg": fg, "headerbar_backdrop": pal["window"],
            "sidebar_bg": pal["sidebar"], "sidebar_fg": fg, "sidebar_backdrop": pal["sidebar"],
            "secondary_sidebar_bg": pal["sidebar"], "secondary_sidebar_fg": fg,
            "card_bg": pal["card"], "card_fg": fg,
            "popover_bg": pal["card"], "popover_fg": fg,
            "dialog_bg": pal["window"], "dialog_fg": fg,
            "thumbnail_bg": pal["card"], "thumbnail_fg": fg,
        })
    return colors


def theme_css(theme: Theme, dark: bool) -> str:
    colors = theme_colors(theme, dark)
    if not colors:
        return ""
    if uses_css_variables():
        body = "\n".join(f"  --{name.replace('_', '-')}-color: {value};" for name, value in colors.items())
        return f":root {{\n{body}\n}}\n"
    return "".join(f"@define-color {name}_color {value};\n" for name, value in colors.items())


def color(name: str) -> str:
    """Reference a libadwaita color in CSS for the running version."""
    return f"var(--{name.replace('_', '-')}-color)" if uses_css_variables() else f"@{name}_color"


def base_css() -> str:
    accent_bg, accent, fg = color("accent_bg"), color("accent"), color("window_fg")
    success, warning, error = color("success"), color("warning"), color("error")
    swatches = []
    for theme in THEMES:
        if theme.accent:
            window = theme.palette.get("window", "#fafafb" if theme.scheme != "dark" else "#242424")
            card = theme.palette.get("card", "#ffffff")
            swatches.append(
                f".swatch-{theme.id} {{ background: linear-gradient(135deg, {window} 0%, {window} 50%, "
                f"{card} 50%, {card} 70%, {theme.accent} 70%, {theme.accent} 100%); }}")
        else:
            swatches.append(
                f".swatch-{theme.id} {{ background: linear-gradient(135deg, #fafafb 0%, #fafafb 50%, "
                f"#242424 50%, #242424 70%, {accent_bg} 70%, {accent_bg} 100%); }}")
    return f"""
.hero-name {{ font-size: 1.45em; font-weight: 800; }}
.hero-sub {{ opacity: 0.75; }}
.big-percent {{ font-size: 3.1em; font-weight: 800; font-feature-settings: "tnum"; }}
.card-title {{ font-weight: 700; opacity: 0.8; }}
.card-pad {{ padding: 18px; }}
levelbar.battery-level trough {{ min-height: 12px; border-radius: 999px; }}
levelbar.battery-level block {{ min-height: 12px; border-radius: 999px; }}
levelbar.battery-level block.filled {{ background-color: {accent_bg}; }}
.stat-value {{ font-weight: 700; font-feature-settings: "tnum"; }}
.stat-label {{ font-size: 0.85em; opacity: 0.7; }}
.pill {{ border-radius: 999px; padding: 2px 10px; font-size: 0.85em; font-weight: 700; }}
.pill.accent {{ background-color: alpha({accent_bg}, 0.18); color: {accent}; }}
.pill.good {{ background-color: alpha({success}, 0.18); color: {success}; }}
.pill.warn {{ background-color: alpha({warning}, 0.2); color: {warning}; }}
.pill.bad {{ background-color: alpha({error}, 0.18); color: {error}; }}
.pill.muted {{ background-color: alpha({fg}, 0.08); }}
.mode-buttons button {{ padding: 8px 14px; }}
.mode-buttons button:checked {{ background-color: {accent_bg}; color: {color("accent_fg")}; }}
.swatch {{ min-width: 132px; min-height: 64px; border-radius: 12px; box-shadow: inset 0 0 0 1px alpha({fg}, 0.15); }}
flowboxchild.theme-tile {{ padding: 6px; border-radius: 16px; }}
flowboxchild.theme-tile:selected {{ background-color: alpha({accent_bg}, 0.18); }}
flowboxchild.theme-tile:selected .swatch {{ box-shadow: inset 0 0 0 3px {accent_bg}; }}
.check-icon {{ color: {success}; }}
.warn-icon {{ color: {warning}; }}
.error-icon {{ color: {error}; }}
{chr(10).join(swatches)}
"""


class ThemeManager:
    def __init__(self):
        display = Gdk.Display.get_default()
        self.style = Adw.StyleManager.get_default()
        self.base = Gtk.CssProvider()
        self.theme_provider = Gtk.CssProvider()
        self._load(self.base, base_css())
        Gtk.StyleContext.add_provider_for_display(display, self.base, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        Gtk.StyleContext.add_provider_for_display(display, self.theme_provider,
                                                  Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1)
        self.theme = THEME_BY_ID["system"]
        self.scheme_pref = "system"
        self.style.connect("notify::dark", lambda *_a: self._reload())

    @staticmethod
    def _load(provider: Gtk.CssProvider, css: str) -> None:
        try:
            provider.load_from_string(css)  # GTK >= 4.12
        except AttributeError:
            provider.load_from_data(css, -1)

    def apply(self, theme_id: str, scheme_pref: str) -> None:
        self.theme = THEME_BY_ID.get(theme_id, THEME_BY_ID["system"])
        self.scheme_pref = scheme_pref
        scheme = self.theme.scheme or scheme_pref
        self.style.set_color_scheme({
            "dark": Adw.ColorScheme.FORCE_DARK,
            "light": Adw.ColorScheme.FORCE_LIGHT,
        }.get(scheme, Adw.ColorScheme.DEFAULT))
        self._reload()

    def _reload(self) -> None:
        self._load(self.theme_provider, theme_css(self.theme, self.style.get_dark()))
