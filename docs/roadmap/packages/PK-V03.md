---
id: PK-V03
title: Dell Alienware and G series
size: M
status: in-progress
depends_on: []
---

# PK-V03: Dell Alienware and G series

## Scope

Dell gaming laptops through the mainline `alienware-wmi` driver (AWCC interface).

| What | Interface | Feature ID | Tier |
|---|---|---|---|
| Power mode, including G-Mode on models that have it | `platform_profile` | `power.profile` | stable (generic) |
| Temperatures and fan speeds | hwmon | `sensors.*` | stable (generic) |
| Fan boost | `fan[1-4]_boost`, 0–255 | `fan.boost` (a range instead of on/off) | stable: mainline attribute |

`fan.boost` is a toggle on MSI. Here it is a value per fan, so the package decides whether `fan.boost` becomes a range feature or a new ID such as `fan.boost_level` is needed, and records the decision in SPEC.md first.

## Sources

- [Documentation/admin-guide/laptops/alienware-wmi.rst](https://github.com/torvalds/linux/blob/master/Documentation/admin-guide/laptops/alienware-wmi.rst)
- [Documentation/wmi/devices/alienware-wmi.rst](https://github.com/torvalds/linux/blob/master/Documentation/wmi/devices/alienware-wmi.rst)
- [Documentation/ABI/testing/sysfs-platform-alienware-wmi](https://github.com/torvalds/linux/blob/master/Documentation/ABI/testing/sysfs-platform-alienware-wmi)
- [drivers/platform/x86/dell/alienware-wmi-wmax.c](https://github.com/torvalds/linux/blob/master/drivers/platform/x86/dell/alienware-wmi-wmax.c)

## Steps

- [ ] Read the docs and `alienware-wmi-wmax.c` for the target kernel: profiles, G-Mode, the hwmon channels and where `fan*_boost` lives. Record it in the session log. Commit.
- [ ] Decide the feature ID for the boost value (SPEC.md §9 first). Commit.
- [ ] Dell plugin from the template: `VENDOR` (DMI `Alienware` and `Dell Inc.`), naming, product lines (Alienware, Dell G) in `devices.toml`. Commit.
- [ ] Synthetic fixtures `dell/alienware-m16` and `dell/g15`. Test. Commit.
- [ ] Fan boost backend, write manifest with the 0–255 range, tests for range and rejected values. Commit.
- [ ] `docs/vendors/dell.md`, README and README.id.md support table, CHANGELOG, Indonesian strings. Commit.

## Done when

- Both fixtures show the power mode (with G-Mode where present), sensors and the fan boost per fan.
- Dell is listed as unverified.

## Session log

- 2026-12-04: package created (Phase 5).
