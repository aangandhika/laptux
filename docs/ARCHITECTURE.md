# Architecture

This document explains how Lenovo Control is put together, so you can find your way around the code quickly.

## Overview

```mermaid
flowchart LR
    subgraph User session
        GUI["GUI<br/>GTK 4 + libadwaita"]
        Tray["Tray<br/>StatusNotifierItem + DBusMenu"]
        CLI["lenovoctl"]
    end

    GUI --> Controller["gui/controller.py<br/>threads + async pkexec"]
    Tray --> Controller
    Controller --> Registry
    CLI --> Registry["features/__init__.py<br/>feature registry"]

    Registry --> Backends["Backends<br/>features/*.py"]
    Backends -->|read always, write if unprivileged| Sys["sysfs / procfs<br/>sysfs.py"]
    Backends -->|as the user| DBus["D-Bus: power-profiles-daemon, UPower"]
    Backends -->|as the user| Tools["gsettings, wpctl, nvidia-smi, fwupdmgr"]

    Controller -->|privileged write| Pkexec["pkexec"]
    CLI -->|privileged write| Pkexec
    Pkexec --> Helper["lenovo-control-helper<br/>(root, validated)"]
    Helper --> Backends
    Helper --> State["/var/lib/lenovo-control/state.json"]
    Service["systemd restore service<br/>+ system-sleep hook"] --> Helper
```

## Core concepts

### Features and backends

A **feature** is one setting the user sees, with a stable id such as `battery.charge_mode`, `power.profile` or `input.fn_lock`. A **backend** is one way to implement it on some hardware or software stack.

| Feature id | Backends, in order of preference |
|---|---|
| `battery.charge_mode` | `ChargeTypes` (`charge_types`), `IdeapadConservationLegacy` (`conservation_mode`) |
| `battery.thresholds` | `ChargeThresholds` |
| `battery.charge_behaviour` | `ChargeBehaviour` |
| `power.profile` | `PowerProfilesDaemon` (D-Bus), `PlatformProfile` (sysfs) |
| `gpu.mode` | `PrimeSelect`, `EnvyControl` |
| `input.fn_lock` | `FnLock` |
| `input.kbd_backlight` | `KbdBacklightUPower`, `KbdBacklightSysfs` |
| `input.touchpad` | `TouchpadEC`, `GnomeTouchpad` |
| `device.usb_charging` | `AlwaysOnUsb` |
| `device.camera` | `CameraPower` |
| `audio.mic_mute` | `MicMute` |
| `device.fan_mode` | `FanMode` |

`features.resolve(id)` returns the first backend whose `available()` is true, and `features.detect()` returns all available features. The UI and the CLI never know which backend they are talking to.

Every backend declares a few attributes:

| Attribute | Meaning |
|---|---|
| `kind` | `toggle`, `choice`, `range` or `thresholds`. Decides the widget and how values are parsed. |
| `privileged` | Writing needs root, so it goes through the helper. |
| `persist` | The restore service re-applies the value at boot and after resume. |
| `volatile` | The value can change behind our back (hotkeys, other apps), so it is re-read on every refresh. |
| `needs_reboot` | The change takes effect only after a restart. |

`Feature.parse()` validates user input against the hardware's own list of choices. Both the CLI and the helper use it, so the helper never trusts its caller.

### sysfs access and demo mode

All file access goes through `lenovo_control/sysfs.py`. Paths are written as real absolute paths (`/sys/class/power_supply/...`) and resolved with `sysfs.path()`. When the root is moved to a fake tree:

- `demo.py` builds realistic `/sys`, `/proc` and `/etc` trees for five laptops;
- writes are emulated, so bracketed lists like `Fast [Standard] Long_Life` behave like the real kernel attributes and invalid values are rejected;
- `CommandFeature` backends read and write a small JSON store instead of calling D-Bus or external tools.

This is how the unit tests and `--demo` run without hardware or root.

### Privileges

`privileged.needs_helper(feature)` decides how a value is applied:

- Unprivileged features are applied directly as the user. For example, power-profiles-daemon must be called as the user so that GNOME and KDE stay in sync, and gsettings must change the user's own settings.
- Privileged features run `pkexec lenovo-control-helper set <id> <value>`. In the GUI this is asynchronous (`Gio.Subprocess`), so the window never freezes while polkit asks for a password.
- When already root, or in demo mode, the logic runs in-process.

The helper (`helper.py`):

1. checks the id and the value against strict regular expressions;
2. resolves the feature;
3. refuses unprivileged features;
4. validates the value with `Feature.parse()`;
5. writes it;
6. records persistent settings in `state.json`.

### Restore

`lenovo-control-restore.service` runs `lenovo-control-helper restore --wait 20` at boot, and `/usr/lib/systemd/system-sleep/lenovo-control` runs it after resume. The helper re-applies only persistent, privileged settings whose current value differs. It waits for drivers that load late.

## The GUI

| Module | Responsibility |
|---|---|
| `gui/app.py` | `Adw.Application`: argument parsing, language and text direction, themes, tray lifecycle, autostart, live language switching |
| `gui/window.py` | Main window: sidebar, pages, refresh timer (3 s visible, 30 s hidden), close-to-tray |
| `gui/controller.py` | Detection and refreshes on a worker thread; applies values; runs the helper asynchronously |
| `gui/pages.py` | The six pages (My device, Battery, Performance, Devices, System, Settings) |
| `gui/widgets.py` | `Binding` classes that keep a widget in sync with a feature (switch, radio group, combo, mode buttons, thresholds) |
| `gui/themes.py` | Theme definitions; generates CSS for libadwaita ≥ 1.6 (CSS variables) and older versions (named colors) |
| `gui/tray.py` | StatusNotifierItem and DBusMenu implemented directly with Gio |

Refreshes read only *volatile* features. Values that rarely change, such as the GPU mode, are read at start-up and after changes, because querying `prime-select` every few seconds would waste CPU. NVIDIA telemetry is collected only while the Performance page is visible, because `nvidia-smi` would keep the GPU awake.

### Why the tray is implemented by hand

GTK 4 has no tray API, and libappindicator/libayatana-appindicator need GTK 3, which cannot be loaded into a GTK 4 process. The StatusNotifierItem protocol is plain D-Bus, so `gui/tray.py` implements it, together with the `com.canonical.dbusmenu` menu protocol, in under 400 lines of Gio code. When no tray host is present, `Tray.available()` returns False and closing the window quits normally.

## Internationalisation

`i18n.py` loads compiled `.mo` catalogs and falls back to parsing the `.po` files directly. That way a source checkout, or a system without `msgfmt`, still shows translations. The language comes from the app's settings (English by default), never implicitly from the system locale. `tools/extract_strings.py` extracts `_()` and `N_()` strings into `po/lenovo-control.pot` and checks that every catalog is complete. See [TRANSLATING.md](TRANSLATING.md).

## Testing

| Test | What it covers |
|---|---|
| `tests/test_features.py` | Detection, reading, writing and validation on every demo profile |
| `tests/test_helper.py` | Helper validation, refusal of bad input, persistence and restore |
| `tests/test_cli.py` | CLI output, shortcuts, errors and translations |
| `tests/test_i18n.py` | `.po` parser, default language, language codes, placeholders in every catalog |
| `tests/gui_smoke.py` | The real GUI under Xvfb with a fake tray host (`tests/fake_tray_host.py`): pages, widgets, tray menu, close to tray, language switch, quit |
