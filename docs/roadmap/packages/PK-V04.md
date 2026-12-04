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

- [x] Read `acer-wmi.c` and `acer-wmi-battery.c` for the target kernel: which models get `predator_v4`, the profile names, the battery modes. Record it in the session log. Commit.
- [x] Acer plugin from the template: `VENDOR` (DMI `Acer`), naming, product lines (Predator, Nitro, Helios) in `devices.toml`, Acer wording for the health mode if Acer names it differently. Commit.
- [x] Synthetic fixtures `acer/predator-helios-16` and `acer/nitro-5`. Test. Commit.
- [x] Maximum fan speed through the mainline `pwm1_enable`/`pwm2_enable` of the `acer` hwmon device (stable). Tests. Commit. (Added after the research: the driver gained fan control in Linux 6.19.)
- [ ] Linuwu-Sense: list its sysfs attributes and decide which become experimental backends (or none). Record it; implement only what is clearly documented. Tests. Commit.
- [ ] `docs/vendors/acer.md`, README and README.id.md support table, CHANGELOG, Indonesian strings. Commit.

## Done when

- Both fixtures show the power mode and sensors. The Nitro 5 shows the battery health mode and the maximum fan speed through mainline interfaces; the Predator, which runs Linuwu-Sense, shows its battery limiter and fan speed only with experimental features on. (Changed after the research: the mainline battery driver does not list the Predator Helios 16 PH16-71.)
- Acer is listed as unverified; any Linuwu-Sense setting as experimental.

## Session log

- 2026-12-04: package created (Phase 5).
- 2026-12-04: started. Research on `drivers/platform/x86/acer-wmi.c` and `acer-wmi-battery.c` (torvalds/linux master, December 2026, tags v6.18 to v7.4-rc1 for the history) and on Linuwu-Sense (`0x7375646F/Linuwu-Sense`, main of 19 October 2026, `src/linuwu_sense.c` and README):
  - Gaming features of `acer-wmi` come from per-model quirks (DMI substring of `product_name`), or from the module option `predator_v4=1`. Today: `predator_v4` (power modes and sensors) for Predator PH16-71, PHN16-71, PH18-71; power modes, sensors and fan control for Predator PH16-72, PHN16-72 (Helios Neo 16), PT14-51 and Nitro AN515-58, AN16-41, ANV15-51; sensors only for Aspire A315-58G (7.4); the old turbo key and fan quirk for Predator PH315-53. The option `ec_raw_mode` exists and is never touched.
  - Power modes: `platform_profile` handler `acer-wmi` with five choices, always all of them: `low-power` (Acer: Eco), `quiet` (Quiet), `balanced` (Balanced), `balanced-performance` (Acer: Performance), `performance` (Acer: Turbo). The mode key cycles through them, or toggles Turbo when `cycle_gaming_thermal_profile=0`.
  - hwmon device `acer` under `/sys/devices/platform/acer-wmi/hwmon/hwmon<N>/`, without labels: `temp1` CPU, `temp2` GPU, `temp3` a third sensor the driver calls "external temperature 2", `fan1` CPU fan, `fan2` GPU fan; a channel exists only when the firmware reports the sensor.
  - Fan control (Linux 6.19, on the models with the `pwm` quirk): `pwm1`/`pwm2` (0–255, the firmware's percent) and `pwm1_enable`/`pwm2_enable`: `0` = Turbo fan mode (full speed), `1` = custom speed, `2` = automatic.
  - `acer-wmi-battery` (Linux 7.4): on the models in its health mode table (Aspire, Swift, Nitro AN515-57, AN515-58, AN517-54, ANV15-51, Predator PHN16-71, ...) it adds `charge_types` with `Standard` and `Long_Life` to the battery; Long_Life is Acer's health mode, which stops charging at 80% (the original out-of-tree project's README). Elsewhere it only adds the battery temperature. Calibration mode exists in the firmware but is not exposed.
  - Linuwu-Sense (GPL-3.0, DKMS, active): a fork of `acer-wmi` that blacklists the in-kernel module and takes over its platform device. It keeps `platform_profile` and an `acer` hwmon device (temperatures and fans, no `pwm`) and adds a group `predator_sense` or `nitro_sense` under `/sys/devices/platform/acer-wmi/` (README path: `/sys/module/linuwu_sense/drivers/platform:acer-wmi/acer-wmi/...`): `battery_limiter` (0/1, 80%, read back from the firmware), `fan_speed` (`CPU,GPU`, 0 = automatic, 1–100 = percent, read back from the module's cache), `battery_calibration`, `usb_charging` (0/10/20/30), `lcd_override`, `boot_animation_sound`, `backlight_timeout`, plus `turbo_sense/turbo_state` and the four-zone keyboard RGB. Some models read their profile through an EC shared-memory window inside the module.
  - Div Acer Manager Max (DAMX) is a GUI with a daemon (`damx-daemon.service`, formerly `DAMX-Daemon.service`) on top of Linuwu-Sense that sets the same power modes, fans and battery limiter.
  - Decisions: power modes, sensors and the battery health mode stay generic. Acer names (Eco, Performance, Turbo, Battery health mode) come from `devices.toml` for Predator and Nitro, and the `acer` sensors get CPU/GPU labels in the generic sensor list. Mainline `pwm*_enable` becomes a stable `fan.boost` (Turbo fans or automatic, custom speeds never written). From Linuwu-Sense only `battery_limiter` (experimental `battery.charge_mode`, stepping aside for the standard `charge_types`) and `fan_speed` (experimental `fan.boost`: `100,100` or `0,0`); the other attributes have no feature ID (LCD overdrive, boot sound, keyboard timeout, RGB), would be a different setting (USB charging levels) or run a long full discharge (calibration). DAMX joins the conflict list.
