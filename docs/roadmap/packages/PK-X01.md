---
id: PK-X01
title: Firmware attributes (BIOS settings) viewer
size: M
status: in-progress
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

- [ ] Read the ABI document: types (`enumeration`, `integer`, `string`, HP's `ordered-list`), the per-type files, `pending_reboot`, authentication. Record what the viewer shows. Commit.
- [ ] `laptux/backends/generic/firmware_attributes.py`: read every device and attribute through `SysfsRoot`, skipping anything that looks like a password, serial number or asset tag. Synthetic fixture with two devices. Tests. Commit.
- [ ] `laptux list --firmware` (or a `firmware` subcommand) with `--json`. Tests. Commit.
- [ ] A GUI page or section "BIOS settings", grouped by device, search by name, read-only. GUI smoke test. Commit.
- [ ] Add the class to `laptux report --capture` (values only, never `authentication/`). Tests that no secret is captured. Commit.
- [ ] Docs (`docs/vendors/generic.md`), README, CHANGELOG, Indonesian strings. Commit.

## Done when

- The fixture's BIOS settings show in the CLI and the GUI, read-only, with types and possible values.
- No password, serial number or asset tag appears anywhere.

## Session log

- 2026-12-04: package created (Phase 5).
