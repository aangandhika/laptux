---
id: PK-V06
title: HP and Dell business lines
size: M
status: in-progress
depends_on: [PK-X01]
---

# PK-V06: HP and Dell business lines

## Scope

HP (EliteBook, ProBook, ZBook) and Dell (Latitude, Precision, OptiPlex) business laptops expose their BIOS settings through the standard firmware-attributes class: `hp-bioscfg` and `dell-wmi-sysman`. PK-X01 builds the generic viewer; this package adds vendor knowledge on top: which attributes matter (battery charge configuration, USB power, keyboard backlight timeout), their wording, and fixtures.

Writing BIOS settings needs an admin password on many machines and can lock users out; this package stays read-only unless PK-X01 settled a safe write model.

## Sources

- [Documentation/ABI/testing/sysfs-class-firmware-attributes](https://github.com/torvalds/linux/blob/master/Documentation/ABI/testing/sysfs-class-firmware-attributes) (includes the HP-specific `ordered-list` type)
- [drivers/platform/x86/hp/hp-bioscfg/](https://github.com/torvalds/linux/blob/master/drivers/platform/x86/hp/hp-bioscfg)
- [drivers/platform/x86/dell/dell-wmi-sysman/](https://github.com/torvalds/linux/blob/master/drivers/platform/x86/dell/dell-wmi-sysman)
- Dell's own charge settings: [drivers/platform/x86/dell/dell-laptop.c](https://github.com/torvalds/linux/blob/master/drivers/platform/x86/dell/dell-laptop.c) (`charge_types` on many Latitudes)

## Steps

- [ ] Check what PK-X01 delivered and what is still missing for HP and Dell. Record it. Commit.
- [ ] Read both drivers and list the attributes worth showing, with their types. Record it. Commit.
- [ ] Synthetic fixtures `hp/elitebook-840` and `dell/latitude-7440` with a realistic firmware-attributes tree (no serial numbers or asset tags). Test. Commit.
- [ ] Vendor wording and grouping for the viewer (plugin `LABELS` or a new hook), plus Dell's `charge_types` through the generic backend. Tests. Commit.
- [ ] Docs (`docs/vendors/hp.md`, `docs/vendors/dell.md`), README and README.id.md support table, CHANGELOG, Indonesian strings. Commit.

## Done when

- Both fixtures show their BIOS settings in the PK-X01 viewer, grouped and named sensibly, without writing anything.
- Asset tags, serial numbers and passwords never appear in the UI, reports or fixtures.

## Session log

- 2026-12-04: package created (Phase 5).
