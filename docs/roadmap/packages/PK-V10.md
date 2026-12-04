---
id: PK-V10
title: Gigabyte AERO and AORUS
size: M
status: done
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

- [x] Read the module's current release: node path, attribute names and value ranges, the DMI it requires, and what each `charge_mode`/`charge_limit` combination does when read back. Record it in the session log. Commit.
- [x] Gigabyte plugin from the template: `VENDOR` (DMI `GIGABYTE`), AERO and AORUS naming (`product_family`), product lines in `devices.toml`, a check with a docs link when the module is missing. Tests. Commit.
- [x] Synthetic fixtures for both node paths (`aorus_laptop` and `gigabyte_laptop`). Experimental charge limit backend (writes `charge_mode` and `charge_limit` together; 100 means normal charging; never persistent) and fan mode backend; write manifest with only those files. Tests: hidden without experimental features, both paths, rejected values, `debug_method` never in the manifest. Commit.
- [x] A conflict check when another tool (Battery-Health-Charging, GigaCenter) manages the same attributes, if it can be detected reliably; otherwise a note in the docs. Commit.
- [x] `docs/vendors/gigabyte.md`, README and README.id.md support table, CHANGELOG, Indonesian strings. Commit.

## Done when

- The fixtures show the charge limit and the fan mode only with experimental features on, through the helper, for both node paths.
- Gigabyte is listed as unverified, its settings as experimental.

## Session log

- 2026-12-04: package proposed by the PK-V09 research spike. Best started together with a hardware report from an AERO or AORUS owner.
- 2026-12-04: started at the maintainer's request, without a hardware report. Research on gigabyte-laptop-wmi release 0.2.0 (16 July 2026, the version packaged for DKMS and COPR) and master (23 November 2026): `aorus-laptop.c`, `USAGE.md`, `HWMON.md`; GigaCenter's `README.md` and `src/daemon/server.rs`:
  - Node: the platform device and the hwmon device take the module name. Since the rename of 6 September 2024 (0.0.3 and later) the module is `aorus_laptop` and the node `/sys/devices/platform/aorus_laptop/`; before it, `gigabyte_laptop` and `/sys/devices/platform/gigabyte_laptop/`.
  - DMI: the module loads when `board_vendor` is exactly `GIGABYTE` and `product_family` is exactly `AERO`, `AORUS`, `GIGABYTE GAMING`, `GIGABYTE AERO` (AERO 16X) or `Intel`, or `product_name` is `Aero 14`, `P64V6` or `P64V7`. Gigabyte laptops report `sys_vendor` `GIGABYTE`.
  - `charge_mode`: `0` normal, `1` custom; values above 1 are refused (EINVAL). `charge_limit`: 60–100, others refused; it only applies in custom mode, and not at all on the Aero 14-W/K, -W6 and -W7. Both read back what the driver read from the EC at load and what was written since, so another tool writing the EC makes them stale; `charge_limit` can read `0` when the EC reported nothing at load.
  - `fan_mode`: `0` normal, `1` silent, `2` gaming, `3` custom, `4` auto (maximum), `5` fixed; above 5 is refused, a value that does not parse is ignored. Switching from 3–5 to 0–2 turns custom mode off in the driver. Also cached.
  - `gpu_boost`: 0–3, meaning undocumented beyond "three modes on RTX 3000 and newer, one before": not offered.
  - hwmon: unlabelled; `temp1` CPU, `temp2` GPU, `temp3` mainboard, `fan1` CPU, `fan2` GPU, `fan3`/`fan4` extra fans (shown only on models that have them since master); `pwm1`/`pwm2` and their `_enable` are read-only.
  - Other tools: Battery-Health-Charging is a GNOME extension, which the conflict list already finds. GigaCenter writes the EC directly (`ec_sys` with `write_support=1`) and installs `gigacenter-daemon.service`; while it runs, the module's cached values can be wrong.
  - Decisions: a `gigabyte` plugin matching `GIGABYTE`; experimental `battery.charge_end_threshold` (60–100; 100 writes `charge_mode` 0, anything lower writes `charge_limit` first and then `charge_mode` 1; a read of mode 0 shows 100) and experimental `fan.mode` (normal, silent, gaming; 3–5 shown as states, never written), at whichever node exists, never persistent. The manifest names only `charge_mode`, `charge_limit` and `fan_mode` at the two nodes. CPU/GPU/mainboard labels for the unlabelled hwmon channels. GigaCenter joins the conflict list. No `debug_method`, fan curves, custom speeds or GPU boost.
- 2026-12-04: done.
  - Plugin `laptux/vendors/gigabyte/` (DMI `GIGABYTE`): the product name as model ("Gigabyte" added where it is missing), AORUS, AERO and Gigabyte Gaming product lines from `product_family`, a dashboard note with a docs link when gigabyte-laptop-wmi is missing on those lines, and the usual experimental hints (like msi-ec DKMS) when it is loaded.
  - `ChargeLimit` (`battery.charge_end_threshold`, 60–100) and `FanMode` (`fan.mode`: normal, silent, gaming; custom, auto maximum and fixed are states), experimental and never persistent, at `aorus_laptop` or `gigabyte_laptop`. Found on the way: versions before the rename read back custom charge mode as `4`, so any non-zero mode is custom. The manifest names only the three files at both nodes; a test checks that no vendor manifest names `debug_method`, the fan curve, the custom speed or `gpu_boost`.
  - Generic: CPU, GPU and mainboard labels for the module's unlabelled hwmon channels. GigaCenter (`gigacenter-daemon.service`, direct EC writes) joins the conflict list; Battery-Health-Charging was already found as a GNOME battery extension. The Charge thresholds group now shows the Experimental badge and spins only through the backend's range.
  - Fixtures `gigabyte/aorus-16x` (0.2.0) and `gigabyte/aero-15` (before the rename), synthetic. `tests/test_gigabyte.py` (14 tests); 326 unit tests, `id.po` 528/528. Screenshots of the Battery and Devices pages checked with experimental features on.
  - Still unverified, and started without the hardware report this file asked for. Worth checking on a real AERO or AORUS: the DMI strings, whether the charge limit holds after a restart, and that the fan modes match Gigabyte Control Center's.
