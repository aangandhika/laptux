---
id: PK-V08
title: Framework
size: S
status: in-progress
depends_on: []
---

# PK-V08: Framework

## Scope

Research first. Framework laptops use a ChromeOS-style embedded controller (`cros_ec`). The mainline `cros_charge-control` driver adds the standard battery attributes, so the generic backends may already cover the main feature.

| What | Interface | Feature ID |
|---|---|---|
| Charge thresholds and charge behaviour | `charge_control_start_threshold`, `charge_control_end_threshold`, `charge_behaviour` (`cros_charge-control`, needs EC support) | generic |
| Power mode | power-profiles-daemon (no `platform_profile` driver) | generic |
| Keyboard backlight | LED `chromeos::kbd_backlight` (to confirm) | generic |

## Sources

- [drivers/power/supply/cros_charge-control.c](https://github.com/torvalds/linux/blob/master/drivers/power/supply/cros_charge-control.c)
- [drivers/platform/chrome/cros_ec_lpc.c](https://github.com/torvalds/linux/blob/master/drivers/platform/chrome/cros_ec_lpc.c) (how the EC is found on Framework laptops)
- Framework's own Linux documentation, read at the time of the work.

## Steps

- [ ] Read the drivers for the target kernel: which Framework models and EC firmware versions support charge control, the keyboard backlight LED name, fan sensors. Record it. Commit.
- [ ] Synthetic fixture `framework/laptop-13-amd`. If the generic backends cover everything, a plugin is only needed for naming and notes: decide and record it. Tests. Commit.
- [ ] `docs/vendors/framework.md`, README and README.id.md support table, CHANGELOG, Indonesian strings. Commit.

## Done when

- The fixture shows the thresholds, charge behaviour and keyboard backlight through the generic backends.
- Framework is listed as unverified.

## Session log

- 2026-12-04: package created (Phase 5).
