---
id: PK-V01
title: Samsung Galaxy Book
size: S
status: in-progress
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

- [ ] Read the driver for the target kernel and confirm the table above (attribute names, value formats, which models get which attribute). Record the result in the session log. Commit.
- [ ] Copy `laptux/vendors/_template/` to `laptux/vendors/samsung/`: `VENDOR` (DMI `SAMSUNG ELECTRONICS CO., LTD.`, to be confirmed in the driver's DMI table), naming in `support.py`, product lines in `devices.toml`. Tests pass. Commit.
- [ ] Synthetic fixture `tests/fixtures/sysfs/samsung/galaxy-book4-pro/` with the attributes above. The generic backends find the power mode, the stop threshold and the keyboard backlight. Test. Commit.
- [ ] Backends for the firmware attributes (`/sys/class/firmware-attributes/samsung-galaxybook/attributes/<name>/current_value`), write manifest rules, new feature IDs in `core/model.py` if needed. Tests for reading, writing and rejected values. Commit.
- [ ] `docs/vendors/samsung.md` (from `docs/vendors/_template.md`), README and README.id.md support table, CHANGELOG, Indonesian strings. `make check lint typecheck`. Commit.

## Done when

- The fixture shows the power mode, the stop threshold, the keyboard backlight and the firmware-attribute settings, and every value the driver offers can be written through the helper.
- Samsung is listed as unverified in the README.

## Session log

- 2026-12-04: package created (Phase 5).
