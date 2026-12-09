"""GUI smoke test (needs a display, e.g. `xvfb-run dbus-run-session python3 tests/gui_smoke.py`).

Starts the app on the simulated IdeaPad Gaming 3 next to a fake tray host,
clicks through every page, changes settings through the real widgets and the
tray menu, checks that the simulated sysfs files changed, closes the window to
the tray and finally quits from the tray menu.
"""

import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
os.environ["XDG_CACHE_HOME"] = tempfile.mkdtemp()

import gi  # noqa: E402

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gio, GLib  # noqa: E402

from laptux.core import demo, i18n, registry, state, sysfs  # noqa: E402
from laptux.core.commands import DemoStore  # noqa: E402
from laptux.ui import app as app_module  # noqa: E402
from laptux.ui import widgets  # noqa: E402
from laptux.ui.pages import BiosPage  # noqa: E402
from laptux.ui.tray import ID_CONSERVATION, ID_QUIT, ID_RAPID  # noqa: E402
from laptux.ui.widgets import ChoiceGroupBinding, ModeButtonsBinding, SwitchBinding  # noqa: E402

host = subprocess.Popen([sys.executable, os.path.join(HERE, "fake_tray_host.py")], stdout=subprocess.PIPE, text=True)
assert host.stdout.readline().strip() == "ready"

root = demo.activate("ideapad-gaming-3", reset=True)
for unit in ("tlp.service", "power-profiles-daemon.service"):  # another tool on the same setting (PK-X02)
    DemoStore.set(f"service:{unit}", "active")
charge_types = os.path.join(root, "sys/class/power_supply/BAT0/charge_types")
results = []


def check(name, condition):
    results.append((name, bool(condition)))
    print(("PASS " if condition else "FAIL ") + name, flush=True)


def autostart_entry():
    """Start at login writes an entry whose TryExec names the program it starts, then removes it again."""
    app_module.set_autostart(True)
    with open(app_module.autostart_path(), encoding="utf-8") as handle:
        keys = dict(line.split("=", 1) for line in handle.read().splitlines() if "=" in line)
    app_module.set_autostart(False)
    return keys.get("TryExec") and keys.get("Exec") == keys["TryExec"] + " --hidden" and \
        not os.path.exists(app_module.autostart_path())


check("Start at login entry names its program in TryExec", autostart_entry())


def later(seconds, func):
    GLib.timeout_add(int(seconds * 1000), lambda: (func(), False)[1])


def when_rebuilt(seconds, func, tries=40):
    """Like later(), but waits (up to 10 s more) until the window has its pages again.

    Turning experimental features on or off and switching the language rebuild the window after a detection
    in a worker thread; on a busy machine that takes longer than a fixed delay.
    """
    def attempt(left):
        window = application.main_window
        if left and (window is None or "settings" not in window.pages):
            later(0.25, lambda: attempt(left - 1))
            return
        func()

    later(seconds, lambda: attempt(tries))


def menu_call(method, args, signature, callback):
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    bus.call(application.tray.service_name, "/MenuBar", "com.canonical.dbusmenu", method,
             GLib.Variant(signature, args), None, Gio.DBusCallFlags.NONE, 3000, None,
             lambda b, res: callback(b.call_finish(res)))


i18n.setup("en")
application = app_module.Application(start_page="dashboard")
application.set_application_id("io.github.aangandhika.Laptux.Test")


def step1():
    window = application.main_window
    check("window opened", window is not None and window.is_visible())
    check("all pages built", set(window.pages) == {"dashboard", "battery", "performance", "devices", "system", "settings"})
    check("English by default", window.content_page.get_title() == "My device")
    check("tray registered with the tray host", application.tray_active())
    check("conflicting tools shown on the dashboard",
          "TLP and power-profiles-daemon are both running" in window.pages["dashboard"].notice_titles)
    battery = window.pages["battery"]
    check("Charge to full while off offered next to Conservation mode, off by default",
          battery.full_charge_switch is not None and not battery.full_charge_switch.get_active())
    battery.full_charge_switch.set_active(True)
    check("a warning comes before Charge to full while off turns on",
          battery.full_charge_dialog is not None and not battery.full_charge_switch.get_active())
    # Answer once the dialog is shown, as a person would: libadwaita 1.5 ignores closing one that isn't yet.
    later(1.0, lambda: step1a(window, battery))


def close_dialog(dialog):
    """What a click on a button of the dialog does after the response, without an animation."""
    if hasattr(dialog, "force_close"):
        dialog.force_close()
    else:
        dialog.close()


def open_dialog(window):
    return window.get_visible_dialog() if hasattr(window, "get_visible_dialog") else None


def step1a(window, battery):
    dialog = battery.full_charge_dialog
    dialog.emit("response", "cancel")  # what Cancel and Escape send
    close_dialog(dialog)
    later(1.0, lambda: step1a2(window, battery))


def step1a2(window, battery):
    check("cancelling that warning keeps it off", not state.load()["full_charge_off"]
          and not battery.full_charge_switch.get_active() and open_dialog(window) is None)
    battery.full_charge_switch.set_active(True)
    later(1.0, lambda: step1a3(window, battery))


def step1a3(window, battery):
    dialog = battery.full_charge_dialog
    dialog.emit("response", "enable")  # what Turn On sends
    close_dialog(dialog)
    later(1.0, lambda: step1b(window, battery))


def step1b(window, battery):
    check("Charge to full while off turned on and saved", state.load()["full_charge_off"] is True
          and battery.full_charge_switch.get_active() and open_dialog(window) is None)
    battery.full_charge_switch.set_active(False)
    check("turning it off asks nothing", not state.load()["full_charge_off"] and battery.full_charge_dialog is None)
    radio = next(b for b in battery.bindings if isinstance(b, ChoiceGroupBinding) and b.feature_id == "battery.charge_mode")
    radio.checks["rapid"].set_active(True)
    later(1.0, lambda: step2(window))


def step2(window):
    check("rapid charge written to sysfs", "[Fast]" in open(charge_types).read())
    performance = window.pages["performance"]
    check("temperatures shown on the performance page",
          performance.sensor_group.get_visible() and "CPU · Tctl" in performance.sensor_rows)
    dashboard = window.pages["dashboard"]
    switches = [b for b in dashboard.bindings if isinstance(b, SwitchBinding) and b.feature_id == "battery.charge_mode"]
    conservation = next(b for b in switches if b.on_value == "conservation")
    rapid = next(b for b in switches if b.on_value == "rapid")
    check("dashboard rapid switch follows radio", rapid.switch.get_active() and not conservation.switch.get_active())
    modes = next(b for b in dashboard.bindings if isinstance(b, ModeButtonsBinding))
    modes.buttons["performance"].set_active(True)
    for page_id in window.pages:
        window.show_page(page_id)
    window.pages["settings"].flow.get_child_at_index(6).activate()  # Nord
    # BIOS settings (PK-X01): this laptop has none, so give it a think-lmi device and build the page aside.
    attributes = os.path.join(root, "sys/devices/virtual/firmware-attributes/thinklmi/attributes")
    for name, value, possible in (("WakeOnLAN", "ACOnly", "Disable;ACOnly;Enable"), ("SecureBoot", "Enable", "Disable;Enable"),
                                  ("PasswordCountExceededError", "Enable", "Disable;Enable")):
        os.makedirs(os.path.join(attributes, name))
        for field, text in (("type", "enumeration"), ("current_value", value), ("possible_values", possible)):
            with open(os.path.join(attributes, name, field), "w") as handle:
                handle.write(text)
    os.makedirs(os.path.join(root, "sys/class/firmware-attributes"))
    os.symlink(os.path.dirname(attributes), os.path.join(root, "sys/class/firmware-attributes/thinklmi"))
    check("BIOS settings page only where the firmware has settings", "bios" not in window.pages and BiosPage.wanted())
    bios = BiosPage(window)
    later(1.0, lambda: step3(window, bios))


def step3(window, bios):
    check("BIOS settings read in the background, without the password one",
          sorted(s.name for _row, s in bios.rows) == ["SecureBoot", "WakeOnLAN"])
    bios.search.set_text("secure")
    bios._on_search(bios.search)
    check("BIOS settings search", [s.name for row, s in bios.rows if row.get_visible()] == ["SecureBoot"])
    check("power mode stored", DemoStore.get("power.profile") == "performance")
    check("theme saved", application.prefs["theme"] == "nord")
    modes = next(b for b in window.pages["dashboard"].bindings if isinstance(b, ModeButtonsBinding))
    modes.controller.values["power.profile"] = "custom"  # reported by the firmware, cannot be chosen
    modes.sync()
    check("a mode that cannot be chosen is shown as text",
          not any(b.get_active() for b in modes.buttons.values())
          and modes.description.get_label() == "Current mode: Custom")
    modes.controller.values["power.profile"] = "performance"
    modes.sync()

    def got_layout(result):
        _revision, (root_id, _props, children) = result.unpack()
        labels = {child[0]: child[1].get("label", "") for child in children}
        states = {child[0]: child[1].get("toggle-state") for child in children}
        check("tray menu has Open and Quit", labels.get(ID_QUIT) == "Quit" and "Open Laptux" in labels.values())
        check("tray menu shows Rapid Charge as checked", states.get(ID_RAPID) == 1 and states.get(ID_CONSERVATION) == 0)
        check("tray status line shows the battery", any(str(v).startswith("Battery 60%") for v in labels.values()))
        menu_call("Event", (ID_CONSERVATION, "clicked", GLib.Variant("s", ""), 0), "(isvu)",
                  lambda _r: later(1.0, lambda: step4(window)))

    menu_call("GetLayout", (0, -1, []), "(iias)", got_layout)


def step4(window):
    check("conservation turned on from the tray", "[Long_Life]" in open(charge_types).read())
    touchpad = next(b for b in window.pages["devices"].bindings if b.feature_id == "input.touchpad")
    touchpad.row.set_selected(touchpad.values.index("disabled"))
    later(1.0, lambda: step4a(window, touchpad))


def step4a(window, touchpad):
    keep = window.keep_change_dialog
    check("turning the touchpad off asks whether to keep it",
          keep is not None and DemoStore.get("input.touchpad") == "disabled")
    keep.dialog.emit("response", "keep")  # what Keep Change sends
    keep.dialog.force_close()
    later(1.0, lambda: step4b(window, touchpad))


def step4b(window, touchpad):
    check("Keep Change keeps the touchpad off",
          window.keep_change_dialog is None and DemoStore.get("input.touchpad") == "disabled")
    touchpad.row.set_selected(touchpad.values.index("enabled"))
    later(1.0, lambda: step4c(window, touchpad))


def step4c(window, touchpad):
    check("turning the touchpad on asks nothing",
          window.keep_change_dialog is None and DemoStore.get("input.touchpad") == "enabled")
    widgets.KEEP_SECONDS = 1
    touchpad.row.set_selected(touchpad.values.index("disabled"))
    later(3.0, lambda: step4d(window, touchpad))


def step4d(window, touchpad):
    check("without an answer the touchpad comes back on after the countdown",
          window.keep_change_dialog is None and DemoStore.get("input.touchpad") == "enabled"
          and touchpad.values[touchpad.row.get_selected()] == "enabled")
    check("no dialog left open before closing the window", open_dialog(window) is None)
    if open_dialog(window) is not None:
        print("  open dialog:", open_dialog(window).get_heading())
    window.close()
    later(0.5, lambda: step5(window))


def step5(window):
    check("closing the window hides it to the tray", not window.is_visible())
    check("app keeps running in the tray", application.main_window is window)
    application.show_window()
    check("tray can bring the window back", window.is_visible())
    settings = window.pages["settings"]
    check("experimental features are off by default", not settings.experimental_switch.get_active()
          and "has none" in settings.experimental_row.get_subtitle())
    settings.experimental_switch.set_active(True)
    check("a warning comes before experimental features turn on",
          settings.experimental_dialog is not None and not settings.experimental_switch.get_active()
          and not registry.experimental())
    dialog = settings.experimental_dialog
    dialog.emit("response", "cancel")  # what Cancel and Escape send
    dialog.close()
    later(1.0, lambda: step5a(settings))


def step5a(settings):
    check("cancelling the warning keeps them off", settings.experimental_dialog is None and not registry.experimental()
          and application.prefs["experimental_features"] is False and not settings.experimental_switch.get_active())
    settings.apply_experimental(True)  # what the warning's Turn On button does
    when_rebuilt(1.5, step5b)


def step5b():
    window = application.main_window
    check("experimental features turned on and saved", registry.experimental()
          and application.prefs["experimental_features"] is True and window.pages["settings"].experimental_switch.get_active())
    window.pages["settings"].experimental_switch.set_active(False)  # no warning to turn them off
    when_rebuilt(1.5, step5c)


def step5c():
    window = application.main_window
    check("experimental features turned off again", not registry.experimental()
          and application.prefs["experimental_features"] is False)
    window.pages["settings"].lang_row.set_selected(list(i18n.LANGUAGES).index("ja"))
    when_rebuilt(1.5, step6)


def step6():
    window = application.main_window
    check("switching language rebuilds the window", i18n.active_language() == "ja" and window.is_visible())
    check("window title translated", window.content_page.get_title() != "Settings")
    check("demo root active", sysfs.is_fake())
    menu_call("Event", (ID_QUIT, "clicked", GLib.Variant("s", ""), 0), "(isvu)", lambda _r: None)
    later(5.0, lambda: (check("Quit in the tray menu exits", False), application.quit()))


def on_activate(_app):
    later(2.5, step1)


application.connect("activate", on_activate)
application.run([sys.argv[0]])
results.append(("Quit in the tray menu exits", not any(n == "Quit in the tray menu exits" for n, _ in results)))
host.terminate()
failed = [name for name, ok in results if not ok]
print(f"{len(results) - len(failed)}/{len(results)} checks passed")
sys.exit(1 if failed or not results else 0)
