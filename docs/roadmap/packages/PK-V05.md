---
id: PK-V05
title: ASUS
size: M
status: in-progress
depends_on: []
---

# PK-V05: ASUS

## Scope

ASUS laptops already have a strong Linux tool set: `asusd`/`asusctl` and `supergfxd`. Laptux must not compete with them (SPEC.md §16): when those daemons run, Laptux talks to them over D-Bus; otherwise it uses the mainline drivers through the generic backends.

| What | With asusd / supergfxd | Without them |
|---|---|---|
| Charge limit | asusd D-Bus | `charge_control_end_threshold` (`asus-wmi`), generic |
| Power mode | asusd D-Bus | `platform_profile`, generic |
| GPU mode | supergfxd D-Bus | generic `gpu.mode` |
| Panel overdrive, mini-LED, GPU MUX, power limits | asusd | `asus-armoury` firmware attributes (read-only until PK-X01 decides on writing) |

## Sources

- [Documentation/ABI/testing/sysfs-platform-asus-wmi](https://github.com/torvalds/linux/blob/master/Documentation/ABI/testing/sysfs-platform-asus-wmi)
- [drivers/platform/x86/asus-wmi.c](https://github.com/torvalds/linux/blob/master/drivers/platform/x86/asus-wmi.c) and [drivers/platform/x86/asus-armoury.c](https://github.com/torvalds/linux/blob/master/drivers/platform/x86/asus-armoury.c)
- asusctl and supergfxctl: their repositories and D-Bus interface descriptions, read at the time of the work.

## Steps

- [ ] Read the asusd and supergfxd D-Bus interfaces (service names, properties, methods) for their current releases. Record them in the session log. Commit.
- [ ] ASUS plugin from the template: `VENDOR` (DMI `ASUSTeK COMPUTER INC.`), naming, product lines (ROG, TUF, Zenbook, Vivobook). Commit.
- [ ] D-Bus backends (`CommandFeature`) for charge limit, power mode and GPU mode when asusd or supergfxd is active, tried before the generic ones. Demo values in the fixture's `[demo]` table. Tests with and without the daemons. Commit.
- [ ] Synthetic fixtures `asus/rog-zephyrus-g14` (with asusd demo values) and `asus/vivobook` (generic only). Test. Commit.
- [ ] A diagnostics check that points to asusctl for what Laptux leaves to it. `docs/vendors/asus.md`, README and README.id.md support table, CHANGELOG, Indonesian strings. Commit.

## Done when

- With asusd or supergfxd running, Laptux never writes the sysfs attributes they own.
- Without them, the generic backends work on the Vivobook fixture.
- ASUS is listed as unverified.

## Session log

- 2026-12-04: package created (Phase 5).
