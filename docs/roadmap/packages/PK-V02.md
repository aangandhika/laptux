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
| Manual fan control | hwmon `pwm1_enable`, `pwm1` (Victus S and some OMEN boards, chosen by board ID in the driver) | `fan.mode` | experimental until a hardware report confirms it |

Manual fan control can overheat a laptop. It stays experimental until `docs/hardware/hp.md` has a report, and the package documents which `pwm1_enable` values mean what.

## Sources

- [drivers/platform/x86/hp/hp-wmi.c](https://github.com/torvalds/linux/blob/master/drivers/platform/x86/hp/hp-wmi.c): thermal profiles per board family (OMEN v0/v1, Victus, Victus S), the hwmon channels and the board lists.
- [Documentation/ABI/testing/sysfs-class-platform-profile](https://github.com/torvalds/linux/blob/master/Documentation/ABI/testing/sysfs-class-platform-profile)
- hwmon sysfs ABI: [Documentation/hwmon/sysfs-interface.rst](https://github.com/torvalds/linux/blob/master/Documentation/hwmon/sysfs-interface.rst)

There is no admin-guide page for `hp-wmi`; read the driver of the target kernel.

## Steps

- [ ] Read `hp-wmi.c` for the target kernel: which boards get which thermal profiles, which get `pwm1_enable`, and the meaning of each `pwm1_enable` value. Record it in the session log. Commit.
- [ ] HP plugin from the template: `VENDOR` (DMI `HP`), naming, product lines (OMEN, Victus) in `devices.toml`. Commit.
- [ ] Synthetic fixtures `hp/omen-16` (platform_profile, fans) and `hp/victus-16-s` (also `pwm1_enable`). The generic power mode and fan sensors work on both. Test. Commit.
- [ ] Experimental `fan.mode` backend on `pwm1_enable` (automatic and maximum only; no manual PWM curve), write manifest, warning text. Tests: hidden without experimental features, rejected values. Commit.
- [ ] `docs/vendors/hp.md`, README and README.id.md support table, CHANGELOG, Indonesian strings. Commit.

## Done when

- Both fixtures show the power mode and fan speeds; the Victus S fixture shows the fan mode only with experimental features on.
- HP is listed as unverified, its fan control as experimental.

## Session log

- 2026-12-04: package created (Phase 5).
