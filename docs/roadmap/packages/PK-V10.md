---
id: PK-V10
title: Gigabyte AERO and AORUS
size: M
status: in-progress
depends_on: []
---

# PK-V10: Gigabyte AERO and AORUS

## Scope

Gigabyte AERO and AORUS laptops have no driver in the official kernel. The out-of-tree **gigabyte-laptop-wmi** module offers their charge limit, fan modes and sensors. Like msi-ec DKMS on MSI, every setting from it is **experimental** (SPEC.md §9), and Laptux never installs the module. Background and sources: [docs/research/gigabyte.md](../../research/gigabyte.md) (PK-V09).

| What | Interface (`/sys/devices/platform/aorus_laptop/`, older versions `gigabyte_laptop/`) | Feature ID | Tier |
|---|---|---|---|
| Charge limit | `charge_mode` (0 normal, 1 custom) and `charge_limit` (60–100) | `battery.charge_end_threshold` | experimental |
| Fan mode | `fan_mode`: 0 normal, 1 silent, 2 gaming (3–5 need a curve or a fixed speed: not offered) | `fan.mode` | experimental |
| Temperatures and fans | the module's hwmon device | `sensors.*` | generic, nothing to do |
| GPU boost | `gpu_boost` | to be decided | later |

Never: `debug_method` (arbitrary WMI calls), `fan_curve_*` and `fan_custom_speed` (software fan curves are PK-X03).

## Sources

- [tangalbert919/gigabyte-laptop-wmi](https://github.com/tangalbert919/gigabyte-laptop-wmi): `README.md`, `USAGE.md`, `HWMON.md`, `aorus-laptop.c` of the release current at the time of the work.
- [docs/research/gigabyte.md](../../research/gigabyte.md)
- [drivers/input/serio/i8042-acpipnpio.h](https://github.com/torvalds/linux/blob/master/drivers/input/serio/i8042-acpipnpio.h) (DMI `sys_vendor` `GIGABYTE` of Gigabyte laptops)

## Steps

- [ ] Read the module's current release: node path, attribute names and value ranges, the DMI it requires, and what each `charge_mode`/`charge_limit` combination does when read back. Record it in the session log. Commit.
- [ ] Gigabyte plugin from the template: `VENDOR` (DMI `GIGABYTE`), AERO and AORUS naming (`product_family`), product lines in `devices.toml`, a check with a docs link when the module is missing. Tests. Commit.
- [ ] Synthetic fixtures for both node paths (`aorus_laptop` and `gigabyte_laptop`). Experimental charge limit backend (writes `charge_mode` and `charge_limit` together; 100 means normal charging; never persistent) and fan mode backend; write manifest with only those files. Tests: hidden without experimental features, both paths, rejected values, `debug_method` never in the manifest. Commit.
- [ ] A conflict check when another tool (Battery-Health-Charging, GigaCenter) manages the same attributes, if it can be detected reliably; otherwise a note in the docs. Commit.
- [ ] `docs/vendors/gigabyte.md`, README and README.id.md support table, CHANGELOG, Indonesian strings. Commit.

## Done when

- The fixtures show the charge limit and the fan mode only with experimental features on, through the helper, for both node paths.
- Gigabyte is listed as unverified, its settings as experimental.

## Session log

- 2026-12-04: package proposed by the PK-V09 research spike. Best started together with a hardware report from an AERO or AORUS owner.
