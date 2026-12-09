# Architecture

This document explains how Laptux is put together, so you can find your way around the code quickly.

## Overview

```mermaid
flowchart LR
    subgraph User session
        GUI["GUI<br/>GTK 4 + libadwaita"]
        Tray["Tray<br/>StatusNotifierItem + DBusMenu"]
        CLI["laptux"]
    end

    GUI --> Controller["ui/controller.py<br/>threads + async pkexec"]
    Tray --> Controller
    Controller --> Registry
    CLI --> Registry["core/registry.py<br/>matching vendor first, then generic"]

    Registry --> Backends["Backends<br/>vendors/&lt;id&gt;/ and backends/generic/"]
    Backends -->|read always, write if unprivileged| Sys["sysfs / procfs<br/>core/sysfs.py (SysfsRoot)"]
    Backends -->|as the user| DBus["D-Bus: power-profiles-daemon, UPower"]
    Backends -->|as the user| Tools["gsettings, wpctl, nvidia-smi, fwupdmgr"]

    Controller -->|privileged write| Pkexec["pkexec"]
    CLI -->|privileged write| Pkexec
    Pkexec --> Helper["laptux-helper<br/>(root, validated)"]
    Helper --> Backends
    Helper --> State["/var/lib/laptux/state.json"]
    Service["systemd restore service<br/>+ system-sleep hook"] --> Helper
```

## Core concepts

### Features and backends

A **feature** is one setting the user sees, with a vendor-neutral id such as `battery.charge_mode`, `power.profile` or `keyboard.fn_lock` (all of them in `core/model.py`). A **backend** is one way to implement it on some hardware or software stack.

| Feature id | Lenovo plugin (`vendors/lenovo/`) | MSI plugin (`vendors/msi/`, all experimental) | Other plugins (`vendors/samsung/`, `huawei/`, `hp/`, `dell/`, `acer/`, `asus/`, `gigabyte/`) | Generic (`backends/generic/`) |
|---|---|---|---|---|
| `battery.charge_mode` | `IdeapadConservationLegacy` (`conservation_mode`, steps aside when `charge_types` exists) | | Acer `BatteryLimiter` (Linuwu-Sense `battery_limiter`, experimental, steps aside when `charge_types` exists) | `ChargeTypes` (`charge_types`) |
| `battery.charge_start_threshold` | | hidden (`DISABLE`: stop − 10) | | `ChargeStartThreshold` |
| `battery.charge_end_threshold` | | | ASUS `AsusdChargeLimit` (asusd, D-Bus); Gigabyte `ChargeLimit` (gigabyte-laptop-wmi `charge_mode`/`charge_limit`, experimental) | `ChargeEndThreshold` |
| `battery.charge_behaviour` | | | | `ChargeBehaviour` |
| `power.profile` | | `ShiftMode` (`msi-ec/shift_mode`) | ASUS `AsusdPowerProfile` (asusd, D-Bus) | `PowerProfilesDaemon` (D-Bus), `PlatformProfile` (sysfs) |
| `gpu.mode` | | | ASUS `SupergfxdMode` (supergfxd, D-Bus) | `PrimeSelect`, `EnvyControl` |
| `keyboard.fn_lock` | `FnLock` | | Huawei `HuaweiFnLock` (`huawei-wmi/fn_lock_state`) | |
| `keyboard.backlight` | | | | `KbdBacklightUPower`, `KbdBacklightSysfs` |
| `keyboard.fn_win_swap` | | `FnKeyPosition` (`msi-ec/fn_key`) | | |
| `input.touchpad` | `TouchpadEC` | | | `GnomeTouchpad` |
| `usb.always_on` | `AlwaysOnUsb` | | Samsung `UsbCharging` (firmware attribute) | |
| `power.on_lid_open` | | | Samsung `PowerOnLidOpen` (firmware attribute) | |
| `camera.power` | `CameraPower` | `Webcam` (`msi-ec/webcam`) | | |
| `privacy.block_recording` | | | Samsung `BlockRecording` (firmware attribute) | |
| `audio.mic_mute` | | | | `MicMute` |
| `fan.mode` | `FanMode` | `FanMode` (`msi-ec/fan_mode`) | Gigabyte `FanMode` (gigabyte-laptop-wmi `fan_mode`, experimental) | |
| `fan.boost` | | `CoolerBoost` (`msi-ec/cooler_boost`) | HP `MaxFanSpeed` (`hp` hwmon `pwm1_enable`, experimental); Acer `TurboFans` (`acer` hwmon `pwm1_enable`/`pwm2_enable`), `FanSpeed` (Linuwu-Sense `fan_speed`, experimental) | |
| `fan.cpu_boost`, `fan.gpu_boost` | | | Dell `CpuFanBoost`, `GpuFanBoost` (`alienware_wmi` hwmon `fan<N>_boost`, percent per fan role) | |

The Samsung backends subclass the generic `FirmwareAttributeToggle` (`backends/generic/firmware_attributes.py`), which handles on/off attributes of `/sys/class/firmware-attributes`.

`registry.resolve(id)` tries the plugins whose `VENDOR` matches the DMI `sys_vendor` first, then the generic backends, and returns the first one whose `available()` is true. `registry.detect()` returns all available features. The UI and the CLI never know which backend they are talking to.

Backends of tier `experimental` are skipped unless experimental features are on. That choice is one setting per process (`registry.set_experimental()`), so every part of a process picks the same backend for an ID:

- the GUI and the CLI take it from `~/.config/laptux/ui.json` (`experimental_features`, switched in Settings → Advanced after a warning); `laptux --experimental` turns it on for one command;
- callers pass it to the helper as `laptux-helper set --experimental ...`;
- the restore service never turns it on, so experimental settings are never written at boot.

On an MSI laptop with the msi-ec DKMS driver, for example, `power.profile` is power-profiles-daemon with the switch off and the EC's shift mode with it on.

The two charge thresholds are separate features, but the kernel rejects a start at or above the stop. `registry.check_thresholds()` and `registry.write_order()` validate and order them, for the CLI, the GUI, the helper and the restore service alike.

Every backend declares a few attributes:

| Attribute | Meaning |
|---|---|
| `kind` | `toggle`, `choice` or `range`. Decides the widget and how values are parsed. |
| `tier` | `stable` (mainline interfaces, shown by default) or `experimental` (attributes of out-of-tree drivers, hidden until enabled). |
| `privileged` | Writing needs root, so it goes through the helper. |
| `persist` | The restore service re-applies the value at boot and after resume. |
| `volatile` | The value can change behind our back (hotkeys, other apps), so it is re-read on every refresh. |
| `needs_reboot` | The change takes effect only after a restart. |
| `via` | The systemd unit of a daemon the backend changes the setting through (asusd, supergfxd). The conflict list then does not warn about that daemon for this setting. |

`Feature.parse()` validates user input against the hardware's own list of choices. Both the CLI and the helper use it, so the helper never trusts its caller.

### Vendor plugins

Every package `laptux/vendors/<id>/` is a plugin (`core/plugins.py`). Core code has no brand names in it: whatever is specific to a brand comes from the plugin.

| Name | Required | What it gives |
|---|:---:|---|
| `VENDOR` | ✔︎ | The DMI `sys_vendor` values it matches, its kernel modules, the minimum kernel |
| `BACKENDS` | ✔︎ | Feature ID → backend classes, tried before the generic ones |
| `WRITE_MANIFEST` | ✔︎ | What the helper may write for this vendor |
| `LABELS` | | The vendor's wording for a feature or a choice ("Conservation mode" instead of "Long life") |
| `DEVICES` | | Per-model data from the plugin's `devices.toml` (`core/devices.py`): product lines, notes, features to hide, per-model wording |
| `MODULES` | | Kernel modules to list in `laptux report` |
| `describe_device(info)` | | Model name, machine type, product line and display name from DMI |
| `CAPTURE` | | Extra glob patterns for `laptux report --capture`: the driver's own attributes (`VPC2004:*`, `msi-ec`, Samsung's firmware attributes) |
| `DISABLE` | | Feature IDs hidden on every laptop of this vendor (MSI: the start threshold, which the firmware derives from the stop threshold) |
| `BIOS_SETTINGS` | | Words for value names and group corrections of firmware-attributes settings in the read-only BIOS viewer, keyed by device and setting (Dell: `PrimAcUse` is "Primarily AC use") |
| `checks(device, system, detected)` | | Extra hints for `laptux doctor` and the Diagnostics page. A check with a `url` (or a warning) also shows as a card on the dashboard (`doctor.notices()`), for example "The msi-ec driver is not loaded". |

`registry.resolve()` applies them in this order: a feature that the plugin's `DISABLE` or `devices.toml` (for this model) hides is not offered at all, then `LABELS`, then the per-model labels. `registry.explain()` reports a hidden feature as "disabled for this model", and an experimental backend while the switch is off as "experimental, turned off". `device.device_info()` asks the plugin how to name the laptop, and `doctor.run_checks()` adds the plugin's checks and the model notes to the generic ones.

`docs/vendors/<id>.md` documents each plugin, and [docs/vendors/generic.md](vendors/generic.md) the generic backends.

### sysfs access, fixtures and demo mode

All file access goes through one `SysfsRoot` in `laptux/core/sysfs.py`. Paths are written as real absolute paths (`/sys/class/power_supply/...`) and resolved with `sysfs.path()`. Normal users can point the root at a recorded tree with `LAPTUX_SYSFS_ROOT`; root and the helper always use the real `/`.

Recorded laptops are **fixtures** in `tests/fixtures/sysfs/<vendor>/<name>/`:

- `manifest.toml` holds the metadata. `synthetic = true` marks hand-made trees; trees recorded on a real laptop have `synthetic = false`.
- `tree.toml` holds the recorded files, empty directories, symlinks and the values of D-Bus services for demo mode. It is stored as text because sysfs names such as `VPC2004:00` cannot be checked out by Git on Windows.
- `core/fixtures.py` builds a fixture into a real tree. `laptux report --capture` produces an archive in the same format, so a report from real hardware becomes a fixture as it is.

When the root is moved to such a tree:

- `core/demo.py` builds a private, writable copy of a fixture (`--demo-profile NAME`), and the tests do the same;
- writes are emulated, so bracketed lists like `Fast [Standard] Long_Life` behave like the real kernel attributes and invalid values are rejected;
- `CommandFeature` backends read and write a small JSON store instead of calling D-Bus or external tools.

This is how the unit tests and `--demo` run without hardware or root.

### Privileges

`privileged.needs_helper(feature)` decides how a value is applied:

- Unprivileged features are applied directly as the user. For example, power-profiles-daemon must be called as the user so that GNOME and KDE stay in sync, and gsettings must change the user's own settings.
- Privileged features run `pkexec laptux-helper set [--experimental] <id> <value> [<id> <value> ...]`. Several settings go in one call, so there is one password prompt. The GUI does this in a background thread, so the window never freezes while polkit asks for a password.
- When already root, or in demo mode, the logic runs in-process.

The helper (`laptux/helper/`, SPEC.md §10):

1. Uses the real `/` whatever the environment says (`LAPTUX_SYSFS_ROOT` is ignored). The launcher runs `python3 -I` and loads code only from the installed, root-owned directory.
2. Checks every ID and value against strict regular expressions. A value can never be a path.
3. Resolves the feature through the registry and refuses unprivileged ones. `--experimental` lets it pick experimental backends, as the caller does; it adds no path, since every backend is bound by the same manifests.
4. Validates the value with `Feature.parse()` (against the choices the hardware reports) and with the **write manifests** (`laptux/core/manifest.py`) of the generic backends and the installed vendor plugins. A manifest rule lists where the feature may write under `/sys` and which values it accepts (an enum from the hardware, on/off, a number range, or a fan curve that passes `core/curves.py` again).
5. Checks that the charge thresholds keep start < stop, and orders the writes: settings that another write turns off come after it (`model.REAPPLY_AFTER`: fan curves after the power mode).
6. Writes inside a guard (`sysfs.guarded()`): every path must match the feature's manifest rule, segment by segment, and its real location (after symlinks) must stay inside `/sys`. External tools run only if the manifest lists them, from system directories, without a shell and with a clean environment.
7. Records persistent settings in `state.json`, then writes the remembered settings that one of its writes turned off again (`registry.follow_ups()`: fan curves after a power mode change). `privileged.apply_many()` does the same for a power mode the app changed as the user, through power-profiles-daemon or asusd.

Every refusal has a test in `tests/test_helper.py`.

### Restore

`laptux-restore.service` runs `laptux-helper restore --wait 20` at boot, and `/usr/lib/systemd/system-sleep/laptux` runs it after resume. `laptux-shutdown.service` is active from boot without a process; its stop command `laptux-helper shutdown` lifts a limiting charging mode at a power off when "Charge to full while off" is on, and the next restore puts it back (`laptux/core/offcharge.py`, SPEC.md §11.6). The helper re-applies only persistent, privileged settings whose current value differs, or that the backend asks to write every time (`Feature.write_again()`: asus-wmi fan curves, whose enabled flag can outlive the firmware's curve). It waits for drivers that load late. Experimental backends are never persistent and restore never selects them.

## The GUI

| Module | Responsibility |
|---|---|
| `ui/app.py` | `Adw.Application`: argument parsing, language and text direction, themes, tray lifecycle, autostart, live language switching |
| `ui/window.py` | Main window: sidebar, pages, refresh timer (3 s visible, 30 s hidden), close-to-tray |
| `ui/controller.py` | Detection and refreshes on a worker thread; applies values; runs the helper asynchronously |
| `ui/pages.py` | The six pages (My device, Battery, Performance, Devices, System, Settings) |
| `ui/widgets.py` | `Binding` classes that keep a widget in sync with a feature (switch, radio group, combo, mode buttons, thresholds) |
| `ui/themes.py` | Theme definitions; generates CSS for libadwaita ≥ 1.6 (CSS variables) and older versions (named colors) |
| `ui/tray.py` | StatusNotifierItem and DBusMenu implemented directly with Gio |

Refreshes read only *volatile* features. Values that rarely change, such as the GPU mode, are read at start-up and after changes, because querying `prime-select` every few seconds would waste CPU. NVIDIA telemetry is collected only while the Performance page is visible, because `nvidia-smi` would keep the GPU awake.

### Why the tray is implemented by hand

GTK 4 has no tray API, and libappindicator/libayatana-appindicator need GTK 3, which cannot be loaded into a GTK 4 process. The StatusNotifierItem protocol is plain D-Bus, so `ui/tray.py` implements it, together with the `com.canonical.dbusmenu` menu protocol, in under 400 lines of Gio code. When no tray host is present, `Tray.available()` returns False and closing the window quits normally.

## Internationalisation

`i18n.py` loads compiled `.mo` catalogs and falls back to parsing the `.po` files directly. That way a source checkout, or a system without `msgfmt`, still shows translations. The language comes from the app's settings (English by default), never implicitly from the system locale. `tools/extract_strings.py` extracts `_()` and `N_()` strings into `po/laptux.pot` and checks that every catalog is complete. See [TRANSLATING.md](TRANSLATING.md).

## Testing

| Test | What it covers |
|---|---|
| `tests/test_features.py` | Detection, reading, writing and validation on every fixture, the threshold order, standard interfaces without a vendor plugin |
| `tests/test_registry.py` | Vendor backends before generic ones, the experimental tier, `explain()`, feature IDs, the plugin import rule, vendor and generic labels |
| `tests/test_lenovo.py` | Lenovo naming, product lines, `devices.toml` (notes, disabled features, per-model labels), Lenovo diagnostics, a laptop without a plugin |
| `tests/test_lenovo_parity.py` | Every setting of `docs/AUDIT.md` §5 on the Lenovo fixtures: backend, root, restore, value, write, CLI shortcut; the command backends against tool output outside demo mode |
| `tests/test_template.py` | `vendors/_template` is never loaded by itself, and works as a plugin when loaded on purpose |
| `tests/test_hardware_test.py` | The hardware test kit (`tools/hardware_test.py`) on recorded laptops: every CLI check passes and every setting comes back, the MSI driver cases, questions in Indonesian, `--collect-only`, `--after-reboot`, and no serial numbers, UUIDs or MAC addresses in what it writes |
| `tests/test_roadmap.py` | The roadmap package files: front matter, sections, dependencies, the index, the table of `tools/packages.py` |
| `tests/test_conflicts.py` | Every conflicting tool on a recorded laptop (service states and files from the fixture), the `systemctl` calls, the dashboard notices and `laptux status` |
| `tests/test_framework.py` | Framework naming, the generic backends with and without the standard charge control, EC sensors and firmware version, diagnostics, capture |
| `tests/test_bios.py` | The BIOS settings viewer: every device and setting of the firmware-attributes class, types and limits, values only root may read, secrets left out (also from the capture), `authentication/` never read, `laptux bios` text, search and JSON |
| `tests/test_gigabyte.py` | Gigabyte naming, the module check, the experimental charge limit and fan mode at both nodes of gigabyte-laptop-wmi (helper, refused values, states set by other tools, a manifest without `debug_method`), sensors, diagnostics, capture |
| `tests/test_curves.py` | The fan curve value: text forms (also asusctl's), every check and the floor, percent to the driver's 0–255 and back, the manifest's second check, the write order |
| `tests/test_asus_curves.py` | ASUS fan curves: the helper's writes and refusals, the manifest per fan, restore at boot and after resume, writing them again after a power mode change (helper and app), asusd per power mode and its exact `busctl` call, an asusd that does not answer |
| `tests/test_asus.py` | ASUS naming, `busctl` output parsing, the asusd and supergfxd D-Bus backends (as the user, no sysfs writes, not persistent), daemons that do not answer or only start at boot, the generic backends on the Vivobook, conflicts and diagnostics |
| `tests/test_acer.py` | Acer naming, Acer's names for the power modes and the health mode, sensors, the maximum fan speed (helper, unknown states, manifest limited to the acer-wmi hwmon device), Linuwu-Sense (experimental only, stepping aside, manifest, diagnostics), driver checks, capture |
| `tests/test_dell.py` | Dell naming, the G-Mode models in `devices.toml` (a list of patterns), power modes, sensors and charging through the generic backends, the CPU and GPU fan boost (helper, range, manifest limited to the alienware-wmi device, fan labels of Linux 6.16), diagnostics, capture |
| `tests/test_hp.py` | HP naming, power modes and fans through the generic backends, the experimental maximum fan speed (helper, manual state, manifest limited to the hp-wmi device) |
| `tests/test_huawei.py` | Huawei and HONOR naming, thresholds through the helper, Fn Lock (undefined state, manifest), diagnostics, capture |
| `tests/test_samsung.py` | Galaxy Book naming, Samsung wording, the firmware attributes (read, write through the helper, rejected values, other types, the manifest), CLI, diagnostics, capture |
| `tests/test_msi.py` | msi-ec mainline (charge limit only) and DKMS (extra settings only with experimental features on), choices from the driver, the helper with and without `--experimental`, the write manifest, restore, the CLI switch and preference, diagnostics, capture without the debug files |
| `tests/test_helper.py` | Every refusal of SPEC.md §10 (unknown feature, range, start ≥ stop, path-like values, values the hardware does not offer, symlinks out of `/sys`, writes outside the manifest, the environment root, isolated Python, trusted commands), persistence and restore |
| `tests/test_sysfs.py` | `SysfsRoot`, `LAPTUX_SYSFS_ROOT` for users and not for root, `inside_sys()` |
| `tests/test_fixtures.py` | Fixture manifests, no serial number, UUID or MAC address, probing every fixture in under 300 ms |
| `tests/test_sensors.py` | hwmon temperatures and fans |
| `tests/test_report.py` | `laptux report` text and JSON, and `--capture` without serial numbers, UUIDs or MAC addresses, unpacking into a working fixture |
| `tests/test_cli.py` | CLI output, shortcuts, errors, translations, and no GTK for `--help` |
| `tests/test_i18n.py` | `.po` parser, default language, language codes, placeholders in every catalog |
| `tests/gui_smoke.py` | The real GUI under Xvfb with a fake tray host (`tests/fake_tray_host.py`): pages, widgets, tray menu, close to tray, language switch, quit |
