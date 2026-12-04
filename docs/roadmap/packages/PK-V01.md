---
id: PK-V01
title: Samsung Galaxy Book
size: S
status: done
depends_on: []
---

# PK-V01: Samsung Galaxy Book

## Scope

The mainline `samsung-galaxybook` driver (Galaxy Book2 and newer). Almost everything already works through the generic backends; the package adds a Samsung plugin for naming, labels, a fixture and the settings that live in firmware attributes.

| What | Interface | Feature ID | Expected backend |
|---|---|---|---|
| Power mode | `platform_profile` | `power.profile` | generic |
| Charge limit (stop only) | `power_supply/BAT1/charge_control_end_threshold` | `battery.charge_end_threshold` | generic |
| Keyboard backlight | LED `samsung-galaxybook::kbd_backlight` | `keyboard.backlight` | generic |
| USB charging while off | firmware attribute `usb_charging` | `usb.always_on` | Samsung |
| Block camera and microphone | firmware attribute `block_recording` | new ID, for example `privacy.block_recording` | Samsung |
| Power on when the lid opens | firmware attribute `power_on_lid_open` | new ID, for example `power.on_lid_open` | Samsung |

Out of scope: the camera lens cover and anything the driver does not expose.

## Sources

- [Documentation/admin-guide/laptops/samsung-galaxybook.rst](https://github.com/torvalds/linux/blob/master/Documentation/admin-guide/laptops/samsung-galaxybook.rst)
- [drivers/platform/x86/samsung-galaxybook.c](https://github.com/torvalds/linux/blob/master/drivers/platform/x86/samsung-galaxybook.c)
- [Documentation/ABI/testing/sysfs-class-firmware-attributes](https://github.com/torvalds/linux/blob/master/Documentation/ABI/testing/sysfs-class-firmware-attributes)

## Steps

- [x] Read the driver for the target kernel and confirm the table above (attribute names, value formats, which models get which attribute). Record the result in the session log. Commit.
- [x] Copy `laptux/vendors/_template/` to `laptux/vendors/samsung/`: `VENDOR` (DMI `SAMSUNG ELECTRONICS CO., LTD.`, to be confirmed in the driver's DMI table), naming in `support.py`, product lines in `devices.toml`. Tests pass. Commit.
- [x] Synthetic fixture `tests/fixtures/sysfs/samsung/galaxy-book4-ultra/` with the attributes above. The generic backends find the power mode, the stop threshold and the keyboard backlight. Test. Commit.
- [x] Backends for the firmware attributes (`/sys/class/firmware-attributes/samsung-galaxybook/attributes/<name>/current_value`), write manifest rules, new feature IDs in `core/model.py` if needed. Tests for reading, writing and rejected values. Commit.
- [x] `docs/vendors/samsung.md` (from `docs/vendors/_template.md`), README and README.id.md support table, CHANGELOG, Indonesian strings. `make check lint typecheck`. Commit.

## Done when

- The fixture shows the power mode, the stop threshold, the keyboard backlight and the firmware-attribute settings, and every value the driver offers can be written through the helper.
- Samsung is listed as unverified in the README.

## Session log

- 2026-12-04: package created (Phase 5).
- 2026-12-04: started. Research on `drivers/platform/x86/samsung-galaxybook.c` and its documentation (torvalds/linux master, December 2026):
  - The driver exists since **Linux 6.15** (absent in v6.14). It binds to the ACPI devices `SAM0426` to `SAM0430`, not to DMI. Module `samsung_galaxybook`. Every feature is probed at load, so a model may lack some of them.
  - DMI `sys_vendor` is `SAMSUNG ELECTRONICS CO., LTD.` (the value `samsung-laptop.c` matches). A public `dmidecode` of a Galaxy Book4 Ultra shows `product_name` = `960XGL` and family `Galaxy Book4 Ultra` (forum.manjaro.org, "6.15 stable not resolving Galaxy Book hardware issues"): the model name is in `product_family`, the model code in `product_name`.
  - Power modes through `platform_profile`, mapped per model: Silent → `low-power`, Quiet → `quiet`, Optimized → `balanced`, High performance → `performance`. Fn+F11 cycles them. A model with both `low-power` and `quiet` would show two "Quiet" buttons with the generic labels, so the plugin uses Samsung's names.
  - Charge limit: only `charge_control_end_threshold` on the battery (a `power_supply` extension, values 1–100; 100 turns it off). Samsung's Windows apps call it "Battery Saver" and use 50, 60, 70, 80 or 90. Some models turn the limit off when given less than 30.
  - Keyboard backlight: LED `samsung-galaxybook::kbd_backlight`, `max_brightness` 3; Fn+F9 cycles it and the driver reports the change.
  - Firmware attributes under `/sys/class/firmware-attributes/samsung-galaxybook/attributes/`: `power_on_lid_open`, `usb_charging`, `block_recording`. Each has `type` (`enumeration`), `current_value` (`0`/`1`, written with kstrtobool), `default_value` (`0`), `possible_values` (`0;1`), `display_name` and `display_name_language_code`. `block_recording` blocks the camera and the microphone (Fn+F10 toggles it).
  - Decisions: `usb_charging` → `usb.always_on`; new IDs `power.on_lid_open` and `privacy.block_recording` (SPEC §9). Firmware attributes are a standard kernel class, so all three are `stable`; the firmware keeps them, so none is `persist`. The fixture becomes `samsung/galaxy-book4-ultra` (the model with public DMI data) instead of `galaxy-book4-pro`.
- 2026-12-04: done.
  - Plugin `laptux/vendors/samsung/`: naming from `product_family`, Samsung's names for the power modes and hints, a warning with a docs link when `samsung_galaxybook` is not loaded.
  - Generic `FirmwareAttributeToggle` (`backends/generic/firmware_attributes.py`) for on/off firmware attributes; Samsung's three settings subclass it. New IDs `power.on_lid_open` and `privacy.block_recording` (SPEC §9).
  - New plugin hook `CAPTURE` for `laptux report --capture`; the Lenovo and MSI patterns moved out of `core/report.py` into their plugins.
  - Fixture `samsung/galaxy-book4-ultra`, `tests/test_samsung.py` (15 tests). 177 unit tests, GUI smoke test 26/26, `id.po` 428/428.
  - Docs: `docs/vendors/samsung.md`, `docs/vendors/generic.md` (firmware attributes), README and README.id.md, ARCHITECTURE, CONTRIBUTING, CHANGELOG.
  - Still unverified: no Galaxy Book has been tested. Worth checking on real hardware: the real `platform_profile_choices` per model, whether the firmware keeps the three settings across a full power-off, and the DMI fields of other Galaxy Book generations.
