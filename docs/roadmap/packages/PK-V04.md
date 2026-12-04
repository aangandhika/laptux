---
id: PK-V04
title: Acer Predator and Nitro
size: M
status: in-progress
depends_on: []
---

# PK-V04: Acer Predator and Nitro

## Scope

| What | Interface | Feature ID | Tier |
|---|---|---|---|
| Power mode | `platform_profile` from `acer-wmi` (quirk `predator_v4`) | `power.profile` | stable (generic) |
| Temperatures and fan speeds | hwmon from `acer-wmi` | `sensors.*` | stable (generic) |
| Battery health mode | `charge_types` (`Standard`, `Long_Life`) from `acer-wmi-battery` | `battery.charge_mode` | stable (generic `ChargeTypes`) |
| Fan control, RGB and more | Linuwu-Sense (out-of-tree) | to be decided | experimental |

The battery health mode needs no new code: the generic `ChargeTypes` backend handles it. The package adds Acer wording, a fixture and the Linuwu-Sense research.

## Sources

- [drivers/platform/x86/acer-wmi.c](https://github.com/torvalds/linux/blob/master/drivers/platform/x86/acer-wmi.c): `predator_v4` quirk, `platform_profile`, hwmon.
- [Documentation/wmi/devices/acer-wmi-battery.rst](https://github.com/torvalds/linux/blob/master/Documentation/wmi/devices/acer-wmi-battery.rst) and [drivers/platform/x86/acer-wmi-battery.c](https://github.com/torvalds/linux/blob/master/drivers/platform/x86/acer-wmi-battery.c)
- Linuwu-Sense: the project's own repository and README, read at the time of the work.

## Steps

- [ ] Read `acer-wmi.c` and `acer-wmi-battery.c` for the target kernel: which models get `predator_v4`, the profile names, the battery modes. Record it in the session log. Commit.
- [ ] Acer plugin from the template: `VENDOR` (DMI `Acer`), naming, product lines (Predator, Nitro, Helios) in `devices.toml`, Acer wording for the health mode if Acer names it differently. Commit.
- [ ] Synthetic fixtures `acer/predator-helios-16` and `acer/nitro-5`. Test. Commit.
- [ ] Linuwu-Sense: list its sysfs attributes and decide which become experimental backends (or none). Record it; implement only what is clearly documented. Tests. Commit.
- [ ] `docs/vendors/acer.md`, README and README.id.md support table, CHANGELOG, Indonesian strings. Commit.

## Done when

- Both fixtures show the power mode, sensors and the battery health mode through the generic backends.
- Acer is listed as unverified; any Linuwu-Sense setting as experimental.

## Session log

- 2026-12-04: package created (Phase 5).
