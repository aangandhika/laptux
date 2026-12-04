---
id: PK-V02
title: HP OMEN and Victus
size: M
status: in-progress
depends_on: []
---

# PK-V02: HP OMEN and Victus

## Scope

HP gaming laptops through the mainline `hp-wmi` driver.

| What | Interface | Feature ID | Tier |
|---|---|---|---|
| Power mode (thermal profile) | `platform_profile` | `power.profile` | stable (generic) |
| Fan speeds | hwmon `fan*_input` | `sensors.fan_speed` | stable (generic) |
| Maximum fan speed | hwmon `pwm1_enable` of the `hp` chip: `0` maximum, `2` automatic (`1` manual is not offered) | `fan.boost` | experimental until a hardware report confirms it |

Manual fan control can overheat a laptop. It stays experimental until `docs/hardware/hp.md` has a report, and the package documents which `pwm1_enable` values mean what.

## Sources

- [drivers/platform/x86/hp/hp-wmi.c](https://github.com/torvalds/linux/blob/master/drivers/platform/x86/hp/hp-wmi.c): thermal profiles per board family (OMEN v0/v1, Victus, Victus S), the hwmon channels and the board lists.
- [Documentation/ABI/testing/sysfs-class-platform-profile](https://github.com/torvalds/linux/blob/master/Documentation/ABI/testing/sysfs-class-platform-profile)
- hwmon sysfs ABI: [Documentation/hwmon/sysfs-interface.rst](https://github.com/torvalds/linux/blob/master/Documentation/hwmon/sysfs-interface.rst)

There is no admin-guide page for `hp-wmi`; read the driver of the target kernel.

## Steps

- [x] Read `hp-wmi.c` for the target kernel: which boards get which thermal profiles, which get `pwm1_enable`, and the meaning of each `pwm1_enable` value. Record it in the session log. Commit.
- [x] HP plugin from the template: `VENDOR` (DMI `HP`), naming, product lines (OMEN, Victus) in `devices.toml`. Commit.
- [x] Synthetic fixtures `hp/victus-16-d1` (board 8A26, Victus profiles) and `hp/omen-16-wf1` (board 8C77, board-data profiles with manual fan control in the driver). The generic power mode and fan sensors work on both. Test. Commit.
- [ ] Experimental `fan.boost` backend on `pwm1_enable` (maximum or automatic; no manual PWM), write manifest limited to the `hp-wmi` hwmon device. Tests: hidden without experimental features, rejected values. Commit.
- [ ] `docs/vendors/hp.md`, README and README.id.md support table, CHANGELOG, Indonesian strings. Commit.

## Done when

- Both fixtures show the power mode and fan speeds; the Victus S fixture shows the fan mode only with experimental features on.
- HP is listed as unverified, its fan control as experimental.

## Session log

- 2026-12-04: package created (Phase 5).
- 2026-12-04: started. Research on `drivers/platform/x86/hp/hp-wmi.c` (torvalds/linux master, December 2026; very active: dozens of OMEN and Victus boards added in 2026, dual-channel manual PWM in July 2026):
  - Laptops are told apart by DMI `board_name` (four hex digits such as `8A26`). Thermal profiles come in families: OMEN boards from a list taken from OMEN Command Center (`cool`, `balanced`, `performance`), Victus 16-d/16-e boards (`quiet`, `balanced`, `performance`), boards with board data (Victus S and OMEN v1: `low-power` as the equivalent of Eco, `balanced`, `performance`), and every other HP with the WMI thermal interface (`quiet`, `cool`, `balanced`, `performance`). All through `platform_profile`, handler `hp-wmi`.
  - The hwmon device is named `hp` and lives under the platform device: `/sys/devices/platform/hp-wmi/hwmon/hwmon<N>/`. `fan1_input`/`fan2_input` (CPU and GPU fan) are visible when the fan reads back; `pwm1_enable` whenever the fan count is above zero.
  - `pwm1_enable`: `0` = maximum speed (the driver re-sends it every 90 s as a keep-alive), `1` = manual, `2` = automatic (the default at load). Manual mode and `pwm1_input`/`pwm2_input` exist only on boards with board data (fan control); elsewhere writing `1` fails with EOPNOTSUPP.
  - Since October 2026 the hwmon attributes are hidden when no fan is usable (commit e931e54edb0f).
  - DMI `sys_vendor` is `HP` (older models `Hewlett-Packard`); product names look like "Victus by HP Laptop 16-d1xxx" or "OMEN by HP Gaming Laptop 16-wf1xxx" (board IDs from the driver's commit titles; the exact strings are not in the driver).
  - Decisions: map maximum/automatic to **`fan.boost`** (a toggle like MSI's Cooler Boost) instead of `fan.mode`; never offer manual mode (curves are PK-X03); experimental and never persistent (SPEC §17); the write manifest names only `pwm1_enable` under `/sys/devices/platform/hp-wmi/hwmon/`, so no other chip's fans can be written. Power modes and sensors stay generic.
