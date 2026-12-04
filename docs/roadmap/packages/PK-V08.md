---
id: PK-V08
title: Framework
size: S
status: done
depends_on: []
---

# PK-V08: Framework

## Scope

Research first. Framework laptops use a ChromeOS-style embedded controller (`cros_ec`). The mainline `cros_charge-control` driver adds the standard battery attributes, so the generic backends may already cover the main feature.

| What | Interface | Feature ID |
|---|---|---|
| Charge thresholds and charge behaviour | `charge_control_start_threshold`, `charge_control_end_threshold`, `charge_behaviour` (`cros_charge-control`, needs EC support, and steps aside when the EC has Framework's own charge limit) | generic |
| Power mode | power-profiles-daemon (no `platform_profile` driver) | generic |
| Keyboard backlight | LED `chromeos::kbd_backlight` (`cros_kbd_led_backlight`, when the EC reports a PWM keyboard backlight) | generic |
| Temperatures and fans | hwmon `cros_ec` (`cros_ec_hwmon`) | generic |

## Sources

- [drivers/power/supply/cros_charge-control.c](https://github.com/torvalds/linux/blob/master/drivers/power/supply/cros_charge-control.c)
- [drivers/platform/chrome/cros_ec_lpc.c](https://github.com/torvalds/linux/blob/master/drivers/platform/chrome/cros_ec_lpc.c) (how the EC is found on Framework laptops)
- Framework's own Linux documentation, read at the time of the work.

## Steps

- [x] Read the drivers for the target kernel: which Framework models and EC firmware versions support charge control, the keyboard backlight LED name, fan sensors. Record it. Commit.
- [x] Synthetic fixtures `framework/laptop-13-amd` (standard charge control) and `framework/laptop-12th-gen` (Framework's own charge limit). If the generic backends cover everything, a plugin is only needed for naming and notes: decide and record it. Tests. Commit.
- [x] `docs/vendors/framework.md`, README and README.id.md support table, CHANGELOG, Indonesian strings. Commit.

## Done when

- The fixture shows the thresholds, charge behaviour and keyboard backlight through the generic backends. (Done with two fixtures: one with the standard charge control, one where the EC keeps Framework's own limit.)
- Framework is listed as unverified.

## Session log

- 2026-12-04: package created (Phase 5).
- 2026-12-04: started. Research on the ChromeOS EC drivers (torvalds/linux master, December 2026):
  - `cros_ec_lpc.c` (module `cros_ec_lpcs`) finds the EC of Framework laptops by DMI `sys_vendor` `Framework`: product names `Laptop`, `Laptop (12th Gen Intel Core)` and `Laptop (13th Gen Intel Core)` (Microchip EC), and `product_family` `Laptop` for every other model (13 AMD Ryzen, 16 AMD Ryzen, Intel Core Ultra; Nuvoton EC, ACPI `FRMWC004`).
  - `drivers/power/supply/cros_charge-control.c` (since **Linux 6.11**) extends the battery with `charge_behaviour` (`auto`, `inhibit-charge`, `force-discharge`) and, depending on the EC's `EC_CMD_CHARGE_CONTROL` version, the thresholds: v1 none, v2 only `charge_control_end_threshold` (start fixed), v3 both. Values 0–100; the end must not be below the start. Reads come from a driver cache initialised from the EC (v2+).
  - **On Framework laptops whose EC has Framework's own charge-limit command (`FW_EC_CMD_CHARGE_LIMIT`, 0x3E03), the driver refuses to load** ("Framework charge control detected, preventing load") unless the module parameter `probe_with_fwk_charge_control` is set. There the limit is set in the BIOS setup or with `framework_tool --charge-limit` (community.frame.work threads; KDE bug 471900). Laptux loads no modules and sets no parameters, so it explains this in the diagnostics.
  - `cros_ec_hwmon` (since Linux 6.11) gives fan speeds and temperatures, with labels from the EC, under the hwmon name `cros_ec`. Fan PWM control exists only where the EC supports it (not used here; PK-X03).
  - `cros_kbd_led_backlight` creates `chromeos::kbd_backlight` when the EC reports `EC_FEATURE_PWM_KEYB` (`drivers/mfd/cros_ec_dev.c`). Whether every Framework EC reports it is not known.
  - `/sys/class/chromeos/cros_ec/version` holds `RO version`, `RW version` and `Firmware copy`.
  - Decisions: a small plugin for naming, the EC firmware version and two checks (EC driver missing; charge limit kept by Framework's firmware). Thresholds, charge behaviour, keyboard backlight and sensors stay generic. Two fixtures instead of one, to show both cases.
- 2026-12-04: done.
  - Plugin `laptux/vendors/framework/` with no backends of its own: naming from `product_name`, the product lines in `devices.toml`, the running EC firmware from `/sys/class/chromeos/cros_ec/version` (also in `CAPTURE`), a dashboard warning when `cros_ec_lpcs` is missing and a dashboard note with a docs link when the EC keeps Framework's own charge limit.
  - The generic sensors name the `cros_ec` hwmon chip "EC" (also useful on Chromebooks).
  - Fixtures `framework/laptop-13-amd` and `framework/laptop-12th-gen` (synthetic), `tests/test_framework.py` (11 tests); 201 unit tests, `id.po` 438/438.
  - Docs: `docs/vendors/framework.md`, a ChromeOS EC section in `docs/vendors/generic.md`, README and README.id.md, ARCHITECTURE, CHANGELOG.
  - Still unverified. Worth checking on real hardware: which Framework ECs have Framework's own charge-limit command (and therefore no standard thresholds), whether they report a PWM keyboard backlight, and the exact `product_name` of the AMD and Core Ultra models.
