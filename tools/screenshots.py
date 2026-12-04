#!/usr/bin/env python3
"""Retake every image in docs/screenshots/ from demo mode.

    make screenshots
    # or: xvfb-run -a -s "-screen 0 1920x1200x24" dbus-run-session -- python3 tools/screenshots.py

Each window shot runs the real GUI in its own process on a simulated laptop and saves the window
as rendered by GTK. The grids, the light/dark comparison, the terminal picture and tour.gif are
then put together with Pillow.

Needs: GTK 4, libadwaita, Xvfb, the fonts "Adwaita Sans" and Noto (CJK, Devanagari, Arabic, Thai),
and Pillow (in requirements-dev.txt).
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

WIDTH, HEIGHT = 1040, 760  # default window size (window.py)
UI_FONT = "Adwaita Sans 10"
# GNOME's default blue accent. Some distributions patch libadwaita to use another one (Ubuntu: orange),
# so the "System" theme gets this accent explicitly while the screenshots are taken.
GNOME_ACCENT = "#3584e4"


def shot(name, page="dashboard", profile="ideapad-gaming-3", theme="system", scheme="light", lang="en",
         experimental=False):
    return {"name": name, "page": page, "profile": profile, "theme": theme, "scheme": scheme, "lang": lang,
            "experimental": experimental}


SHOTS = [
    shot("dashboard"),
    shot("battery", page="battery"),
    shot("performance", page="performance"),
    shot("devices", page="devices"),
    shot("system", page="system"),
    shot("settings", page="settings"),
    shot("dashboard-id", lang="id"),
    shot("dashboard-dark", scheme="dark"),
    shot("legion-5", profile="legion-5", scheme="dark"),
    shot("thinkpad-t14", page="battery", profile="thinkpad-t14"),
    shot("ideapad-legacy", profile="ideapad-legacy"),
    shot("msi-dkms", page="devices", profile="msi-dkms", experimental=True),
]
THEMES = [("system", "System (follows GNOME)"), ("crimson", "Crimson"), ("ocean", "Ocean"),
          ("forest", "Forest"), ("sunset", "Sunset"), ("latte", "Latte"),
          ("midnight", "Midnight"), ("nord", "Nord"), ("dracula", "Dracula")]
LANGUAGES = [("en", "English"), ("id", "Indonesian"), ("zh_CN", "Chinese (Simplified)"),
             ("hi", "Hindi"), ("es", "Spanish"), ("ar", "Arabic (right-to-left)"),
             ("ja", "Japanese"), ("ru", "Russian"), ("th", "Thai")]
SHOTS += [shot(f"theme-{theme}", theme=theme) for theme, _label in THEMES if theme != "system"]
SHOTS += [shot(f"lang-{code}", lang=code) for code, _label in LANGUAGES if code != "en"]

# Window shots copied to docs/screenshots/ as they are.
PUBLISHED = ["dashboard", "battery", "performance", "devices", "system", "settings", "dashboard-id",
             "legion-5", "thinkpad-t14", "ideapad-legacy", "msi-dkms"]
TOUR = ["dashboard", "battery", "performance", "devices", "system", "settings",
        "theme-crimson", "theme-forest", "theme-latte", "dashboard-dark", "legion-5", "msi-dkms"]


# --------------------------------------------------------------------------
# One window shot (runs in a child process)
# --------------------------------------------------------------------------
def take_shot(spec: dict, path: str) -> int:
    import gi

    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    gi.require_version("Graphene", "1.0")
    from gi.repository import Gio, GLib, Graphene, Gtk

    # GSETTINGS_BACKEND=memory (set by run_shots) keeps this change inside this process.
    source = Gio.SettingsSchemaSource.get_default()
    if source and source.lookup("org.gnome.desktop.interface", True):
        Gio.Settings.new("org.gnome.desktop.interface").set_string("font-name", UI_FONT)

    import dataclasses

    from laptux.core import demo
    from laptux.ui import app as app_module
    from laptux.ui import themes

    themes.THEME_BY_ID["system"] = dataclasses.replace(themes.THEME_BY_ID["system"], accent=GNOME_ACCENT)

    app_module.apply_language(spec["lang"])
    demo.activate(spec["profile"], reset=True)
    if spec.get("experimental"):
        # XDG_CONFIG_HOME is a private directory for this shot (run_shots), so this changes nothing else.
        from laptux.core import prefs

        prefs.save(dict(prefs.load(), experimental_features=True))
    application = app_module.Application(start_page=spec["page"], theme=spec["theme"], scheme=spec["scheme"])
    application.set_application_id("io.github.aangandhika.Laptux.Screenshots")
    result = {"ok": False}

    def on_startup(_app):
        settings = Gtk.Settings.get_default()
        settings.set_property("gtk-font-name", UI_FONT)
        settings.set_property("gtk-enable-animations", False)

    attempts = {"left": 20}

    def capture():
        # A window that is not drawn yet gives no render node: try again shortly. Any other error must
        # still end the run, or the process would wait forever (an exception here is only logged).
        try:
            window = application.main_window
            width, height = window.get_width(), window.get_height()
            snapshot = Gtk.Snapshot.new()
            Gtk.WidgetPaintable.new(window).snapshot(snapshot, width, height)
            node = snapshot.to_node()
            renderer = window.get_renderer()
            if node is None or renderer is None or width <= 0 or height <= 0:
                attempts["left"] -= 1
                if attempts["left"] > 0:
                    return True  # called again by the timeout
                print(f"screenshot {path}: the window was never drawn", file=sys.stderr)
            else:
                texture = renderer.render_texture(node, Graphene.Rect().init(0, 0, width, height))
                texture.save_to_png(path)
                # The window is a little smaller than its default size: GTK keeps a margin for the resize border.
                result["ok"] = True
        except Exception as exc:  # noqa: BLE001 - report and stop instead of hanging
            print(f"screenshot {path}: {exc}", file=sys.stderr)
        application.quit()
        return False

    def first_capture():
        if capture():
            GLib.timeout_add(500, capture)
        return False

    def start_capture(_app):
        GLib.timeout_add(2500, first_capture)

    application.connect("startup", on_startup)
    application.connect("activate", start_capture)
    application.run([sys.argv[0]])
    return 0 if result["ok"] else 1


def run_shots(raw: str, names: set[str] | None) -> None:
    for spec in SHOTS:
        if names and spec["name"] not in names:
            continue
        work = tempfile.mkdtemp(prefix="laptux-shot-")
        env = dict(os.environ, XDG_CONFIG_HOME=os.path.join(work, "config"), XDG_CACHE_HOME=os.path.join(work, "cache"),
                   GDK_BACKEND="x11", GSK_RENDERER="cairo", GTK_A11Y="none", NO_AT_BRIDGE="1",
                   GSETTINGS_BACKEND="memory")
        target = os.path.join(raw, spec["name"] + ".png")
        proc = subprocess.run([sys.executable, __file__, "--shot", json.dumps(spec), target], env=env)
        shutil.rmtree(work, ignore_errors=True)
        if proc.returncode != 0 or not os.path.exists(target):
            sys.exit(f"screenshot {spec['name']} failed")
        print("shot", spec["name"])


# --------------------------------------------------------------------------
# Composites (Pillow)
# --------------------------------------------------------------------------
def font_file(pattern: str) -> str:
    path = subprocess.run(["fc-match", "-f", "%{file}", pattern], capture_output=True, text=True).stdout.strip()
    if not path:
        sys.exit(f"font not found: {pattern}")
    return path


def labelled_grid(raw, items, columns, tile_width, gap, label_height, out):
    from PIL import Image, ImageDraw, ImageFont

    label_font = ImageFont.truetype(font_file("Adwaita Sans:weight=600"), 26)
    first = Image.open(os.path.join(raw, items[0][0] + ".png"))
    tile_height = round(first.height * tile_width / first.width)
    rows = (len(items) + columns - 1) // columns
    canvas = Image.new("RGBA", (columns * tile_width + (columns - 1) * gap,
                                rows * (tile_height + label_height) + (rows - 1) * gap // 2), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    for index, (name, label) in enumerate(items):
        x = (index % columns) * (tile_width + gap)
        y = (index // columns) * (tile_height + label_height + gap // 2)
        tile = Image.open(os.path.join(raw, name + ".png")).convert("RGBA")
        canvas.alpha_composite(tile.resize((tile_width, tile_height), Image.Resampling.LANCZOS), (x, y))
        draw.text((x + tile_width / 2, y + tile_height + label_height / 2), label, font=label_font,
                  fill=(118, 118, 118, 255), anchor="mm")
    canvas.save(out, optimize=True)


def tour(raw, out):
    from PIL import Image

    first = Image.open(os.path.join(raw, TOUR[0] + ".png"))
    size = (860, round(first.height * 860 / first.width))
    frames = [Image.open(os.path.join(raw, name + ".png")).convert("RGB").resize(size, Image.Resampling.LANCZOS)
              for name in TOUR]
    palette = frames[0].quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    frames = [frame.quantize(palette=palette, dither=Image.Dither.NONE) for frame in frames]
    durations = [1800] * (len(frames) - 1) + [2600]
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=durations, loop=0, optimize=True,
                   disposal=1)


# --------------------------------------------------------------------------
# Terminal picture: the real CLI output on a simulated laptop
# --------------------------------------------------------------------------
class _Tty(io.StringIO):
    def isatty(self):
        return True


def cli_output(argv: list[str]) -> str:
    from laptux import cli

    buffer = _Tty()
    with contextlib.redirect_stdout(buffer):
        cli.main(argv)
    return buffer.getvalue()


COLORS = {"default": (230, 232, 236), "1": (255, 255, 255), "2": (139, 145, 160), "31": (255, 123, 114),
          "32": (126, 231, 135), "33": (227, 196, 107), "36": (121, 192, 255)}
PROMPT = [("you@laptop", (126, 231, 135), True), (":", (230, 232, 236), False), ("~", (121, 192, 255), True),
          ("$ ", (230, 232, 236), False)]


def ansi_segments(line: str) -> list[tuple[str, tuple, bool]]:
    segments, color, bold = [], COLORS["default"], False
    for part in re.split(r"(\x1b\[[0-9;]*m)", line):
        match = re.fullmatch(r"\x1b\[([0-9;]*)m", part)
        if match:
            code = match.group(1) or "0"
            if code == "0":
                color, bold = COLORS["default"], False
            elif code == "1":
                color, bold = COLORS["1"], True
            else:
                color = COLORS.get(code, color)
        elif part:
            segments.append((part, color, bold))
    return segments


def terminal(out: str) -> None:
    from PIL import Image, ImageDraw, ImageFont

    os.environ["XDG_CACHE_HOME"] = tempfile.mkdtemp(prefix="laptux-cli-")
    os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp(prefix="laptux-cli-")
    session = [(["--demo", "--demo-reset", "status"], "laptux --demo status"),
               (["--demo", "conservation", "off"], "laptux --demo conservation off"),
               (["--demo", "mode", "performance"], "laptux --demo mode performance")]
    lines: list[list[tuple[str, tuple, bool]]] = []
    for argv, typed in session:
        lines.append(PROMPT + [(typed, COLORS["default"], False)])
        for raw_line in cli_output(argv).rstrip("\n").split("\n"):
            plain = re.sub(r"\x1b\[[0-9;]*m", "", raw_line)
            if len(plain) <= 96:
                lines.append(ansi_segments(raw_line))
                continue
            indent = len(plain) - len(plain.lstrip())
            for piece in textwrap.wrap(plain.strip(), 96 - indent):
                lines.append([(" " * indent + piece, COLORS["2"], False)])
        lines.append([])
    lines.append(PROMPT + [("█", COLORS["default"], False)])

    regular = ImageFont.truetype(font_file("DejaVu Sans Mono"), 16)
    bold = ImageFont.truetype(font_file("DejaVu Sans Mono:bold"), 16)
    title_font = ImageFont.truetype(font_file("Adwaita Sans:weight=600"), 15)
    char_width = regular.getlength("M")
    line_height, pad, header = 22, 22, 40
    width = round(pad * 2 + char_width * 98)
    height = header + pad * 2 + line_height * len(lines)
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((0, 0, width - 1, height - 1), radius=12, fill=(30, 31, 41, 255))
    draw.rounded_rectangle((0, 0, width - 1, header + 12), radius=12, fill=(44, 45, 58, 255))
    draw.rectangle((0, header, width - 1, header + 12), fill=(30, 31, 41, 255))
    draw.text((width / 2, header / 2), "laptux — Terminal", font=title_font, fill=(210, 212, 220, 255),
              anchor="mm")
    draw.ellipse((width - 30, header / 2 - 9, width - 12, header / 2 + 9), fill=(70, 72, 88, 255))
    draw.text((width - 21, header / 2), "×", font=title_font, fill=(210, 212, 220, 255), anchor="mm")
    y = header + pad
    for segments in lines:
        x = pad
        for text, color, is_bold in segments:
            font = bold if is_bold else regular
            draw.text((x, y), text, font=font, fill=color + (255,))
            x += font.getlength(text)
        y += line_height
    image.save(out, optimize=True)


# --------------------------------------------------------------------------
def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", default=os.path.join(ROOT, "docs", "screenshots"))
    parser.add_argument("--only", nargs="*", help="retake only these window shots (for checking)")
    parser.add_argument("--shot", nargs=2, metavar=("SPEC", "PATH"), help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.shot:
        return take_shot(json.loads(args.shot[0]), args.shot[1])
    if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        sys.exit("No display. Run it under xvfb-run, see the top of this file.")

    raw = tempfile.mkdtemp(prefix="laptux-screenshots-")
    run_shots(raw, set(args.only) if args.only else None)
    if args.only:
        print("raw shots in", raw)
        return 0
    os.makedirs(args.out, exist_ok=True)
    for name in PUBLISHED:
        shutil.copyfile(os.path.join(raw, name + ".png"), os.path.join(args.out, name + ".png"))
    theme_items = [("dashboard" if t == "system" else f"theme-{t}", label) for t, label in THEMES]
    labelled_grid(raw, theme_items, 3, 516, 34, 70, os.path.join(args.out, "themes-grid.png"))
    lang_items = [("dashboard" if c == "en" else f"lang-{c}", label) for c, label in LANGUAGES]
    labelled_grid(raw, lang_items, 3, 516, 34, 70, os.path.join(args.out, "languages-grid.png"))
    labelled_grid(raw, [("dashboard", "Light"), ("dashboard-dark", "Dark")], 2, 800, 32, 48,
                  os.path.join(args.out, "light-dark.png"))
    tour(raw, os.path.join(args.out, "tour.gif"))
    terminal(os.path.join(args.out, "cli.png"))
    shutil.rmtree(raw, ignore_errors=True)
    print("saved to", args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
