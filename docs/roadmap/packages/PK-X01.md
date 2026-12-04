---
id: PK-X01
title: Firmware attributes (BIOS settings) viewer
size: M
status: done
depends_on: []
---

# PK-X01: Firmware attributes (BIOS settings) viewer

## Scope

A read-only page for `/sys/class/firmware-attributes/`: every BIOS setting the firmware exposes to Linux, with its type, current value and possible values. Drivers that use this class include `think-lmi` (Lenovo), `dell-wmi-sysman`, `hp-bioscfg`, `samsung-galaxybook`, `lenovo-wmi-other` and `asus-armoury`.

Read-only first. Writing BIOS settings can require an admin password and can make a machine unbootable; a write model needs its own decision in SPEC.md before any code.

## Sources

- [Documentation/ABI/testing/sysfs-class-firmware-attributes](https://github.com/torvalds/linux/blob/master/Documentation/ABI/testing/sysfs-class-firmware-attributes)
- [drivers/firmware/firmware_attributes_class.c](https://github.com/torvalds/linux/blob/master/drivers/firmware/firmware_attributes_class.c)

## Steps

- [x] Read the ABI document: types (`enumeration`, `integer`, `string`, HP's `ordered-list`), the per-type files, `pending_reboot`, authentication. Record what the viewer shows. Commit.
- [x] `laptux/backends/generic/firmware_attributes.py`: read every device and attribute through `SysfsRoot`, skipping anything that looks like a password, serial number or asset tag. Synthetic fixture with two devices. Tests. Commit.
- [x] `laptux list --firmware` (or a `firmware` subcommand) with `--json`. Tests. Commit.
- [x] A GUI page or section "BIOS settings", grouped by device, search by name, read-only. GUI smoke test. Commit.
- [x] Add the class to `laptux report --capture` (values only, never `authentication/`). Tests that no secret is captured. Commit.
- [x] Docs (`docs/vendors/generic.md`), README, CHANGELOG, Indonesian strings. Commit.

## Done when

- The fixture's BIOS settings show in the CLI and the GUI, read-only, with types and possible values.
- No password, serial number or asset tag appears anywhere.

## Session log

- 2026-12-04: package created (Phase 5).
- 2026-12-04: started. Research on `Documentation/ABI/testing/sysfs-class-firmware-attributes` and the drivers that create devices in the class (torvalds/linux master, December 2026):
  - Devices: `thinklmi` (think-lmi, ThinkPad and other Lenovo business machines), `lenovo-wmi-other-<n>` (Legion power limits), `dell-wmi-sysman`, `hp-bioscfg`, `samsung-galaxybook`, `asus-armoury` (Linux 6.19+) and `coreboot-cfr` (coreboot options). Each sits at `/sys/devices/virtual/firmware-attributes/<device>/`, linked from `/sys/class/firmware-attributes/<device>`.
  - Settings: one directory per setting in `attributes/`, with the mandatory `type` and `current_value`, and optionally `default_value`, `display_name`, `display_name_language_code`. By type: `enumeration` has `possible_values` (separated by `;`), `integer` has `min_value`, `max_value`, `scalar_increment`, `string` has `min_length`, `max_length`, HP's `ordered-list` has `elements`. Dell adds `dell_modifier` and `dell_value_modifier` (rules such as `[SuppressIfNot:AutoOn=SelectDays]`). think-lmi guesses the type: `enumeration` when its possible values contain `;`, else `string`.
  - Files directly in `attributes/`, not settings: `pending_reboot` (1 while changes wait for a restart), `reset_bios`, `save_settings` (Lenovo bulk saving), `debug_cmd` (write-only). HP also has directories without `type`, such as `Sure_Start` audit logs.
  - `authentication/`: BIOS passwords and certificates (`Admin`, `System`, HP SPM keys) with write-only password files. The viewer never reads it.
  - Who may read: `current_value` is mode 0600 on think-lmi and dell-wmi-sysman (enumerations), so only root reads ThinkPad and Dell values; 0644 on hp-bioscfg, samsung-galaxybook, asus-armoury and coreboot-cfr. Names, types and possible values are world-readable everywhere. On think-lmi every read is a WMI call.
  - Decisions: a read-only reader in `backends/generic/firmware_attributes.py`; settings whose name looks like a password, serial number, asset or ownership tag, UUID or CT number are skipped, and values go through the report's UUID and MAC scrubbing. Values that need root are marked, not fetched through the helper (that would be a new privileged read; PK-V06 decides when it needs Dell values). CLI `laptux bios [--json] [SEARCH]` (`firmware` could be mistaken for fwupd's firmware updates). A "BIOS settings" page that exists only when the laptop has such a device, read in the background, with search. The capture takes the settings' files except secrets and `authentication/`. Writing stays out of scope (SPEC.md decision first).
- 2026-12-04: done.
  - Reader `read_devices()` in `backends/generic/firmware_attributes.py`: devices with their settings (type, value, default, choices or elements, limits) and `pending_reboot`; names checked before any file of a setting is read; `authentication/` never read; values scrubbed; values only root may read marked. A test proves the reader never opens `authentication/` or a secret setting.
  - CLI `laptux bios [--json] [SEARCH]` (listed in the help and SPEC.md §11.4), with "?" and a `sudo` hint for values only root may read.
  - GUI "BIOS settings" page, only where a device exists (`Page.wanted()`), read in the background, grouped by device, with search and reload; the GUI smoke test builds it on a think-lmi device it creates (30/30).
  - Capture: the settings' files and `pending_reboot` are in `laptux report --capture`, filtered by the same rules (`secret_path()`), never `authentication/`.
  - Fixture: the ThinkPad T14 got a `thinklmi` device (six settings, one named like a password, an `authentication/` directory). Instead of a second fixture device, `tests/test_bios.py` adds an `hp-bioscfg` device at run time with secrets, an ordered list, an integer and a MAC address; the Galaxy Book fixture covers `samsung-galaxybook`. 15 tests; 341 unit tests, `id.po` 551/551.
  - Found on the way: `run_in_thread` handed results back as idle callbacks, which waited for seconds while GTK kept drawing (the System page's Diagnostics too); they now run at default priority. That made a refresh race visible in the GUI smoke test (a refresh overlapping a write could put the old value back), fixed with a write counter in the controller.
  - Not done: writing BIOS settings (needs a SPEC.md decision), reading root-only values through the helper (PK-V06 decides when Dell needs them).
