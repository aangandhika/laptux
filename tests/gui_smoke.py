"""GUI smoke test (needs a display, e.g. `xvfb-run python3 tests/gui_smoke.py`).

Starts the app on the simulated IdeaPad Gaming 3, clicks through every page,
changes settings through the real widgets and checks that the simulated
sysfs files changed.
"""

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("XDG_CONFIG_HOME", tempfile.mkdtemp())
os.environ.setdefault("XDG_CACHE_HOME", tempfile.mkdtemp())

import gi  # noqa: E402

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import GLib  # noqa: E402

from lenovo_control import demo, sysfs  # noqa: E402
from lenovo_control.gui import app as app_module  # noqa: E402
from lenovo_control.gui.widgets import ChoiceGroupBinding, ModeButtonsBinding, SwitchBinding  # noqa: E402

root = demo.activate("ideapad-gaming-3", reset=True)
charge_types = os.path.join(root, "sys/class/power_supply/BAT0/charge_types")
results = []


def check(name, condition):
    results.append((name, bool(condition)))
    print(("PASS " if condition else "FAIL ") + name, flush=True)


def wait_then(seconds, func):
    GLib.timeout_add(int(seconds * 1000), lambda: (func(), False)[1])


application = app_module.Application(start_page="dashboard")
application.set_application_id("io.github.lenovocontrol.LenovoControl.Test")


def step1():
    window = application.props.active_window
    check("window opened", window is not None)
    check("all pages built", set(window.pages) == {"dashboard", "battery", "performance", "devices", "system", "settings"})
    battery = window.pages["battery"]
    radio = next(b for b in battery.bindings if isinstance(b, ChoiceGroupBinding) and b.feature_id == "battery.charge_mode")
    radio.checks["rapid"].set_active(True)
    wait_then(1.0, lambda: step2(window))


def step2(window):
    check("rapid charge written to sysfs", "[Fast]" in open(charge_types).read())
    dashboard = window.pages["dashboard"]
    switches = [b for b in dashboard.bindings if isinstance(b, SwitchBinding) and b.feature_id == "battery.charge_mode"]
    conservation = next(b for b in switches if b.on_value == "conservation")
    rapid = next(b for b in switches if b.on_value == "rapid")
    check("dashboard rapid switch follows radio", rapid.switch.get_active() and not conservation.switch.get_active())
    conservation.switch.set_active(True)
    wait_then(1.0, lambda: step3(window, conservation, rapid))


def step3(window, conservation, rapid):
    check("conservation written to sysfs", "[Long_Life]" in open(charge_types).read())
    check("rapid switch turned itself off", not rapid.switch.get_active())
    modes = next(b for b in window.pages["dashboard"].bindings if isinstance(b, ModeButtonsBinding))
    modes.buttons["performance"].set_active(True)
    for page_id in window.pages:
        window.show_page(page_id)
    window.pages["settings"].flow.get_child_at_index(6).activate()  # Nord
    wait_then(1.0, lambda: step4(window))


def step4(window):
    from lenovo_control.commands import DemoStore

    check("power mode stored", DemoStore.get("power.profile") == "performance")
    check("theme saved", application.prefs["theme"] == "nord")
    check("demo root active", sysfs.is_fake())
    application.quit()


def on_activate(_app):
    wait_then(2.0, step1)


application.connect("activate", on_activate)
application.run([sys.argv[0]])
failed = [name for name, ok in results if not ok]
print(f"{len(results) - len(failed)}/{len(results)} checks passed")
sys.exit(1 if failed or not results else 0)
