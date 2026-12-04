---
id: PK-V03
title: Dell Alienware and G series
size: M
status: done
depends_on: []
---

# PK-V03: Dell Alienware and G series

## Scope

Dell gaming laptops through the mainline `alienware-wmi` driver (AWCC interface).

| What | Interface | Feature ID | Tier |
|---|---|---|---|
| Power mode, including G-Mode on models that have it | `platform_profile` | `power.profile` | stable (generic) |
| Temperatures and fan speeds | hwmon | `sensors.*` | stable (generic) |
| Fan boost | `fan[1-6]_boost`, 0–255 | `fan.cpu_boost`, `fan.gpu_boost` (0–100 %) | stable: mainline attribute |

`fan.boost` is a toggle on MSI. Here it is a value per fan, so the package decides whether `fan.boost` becomes a range feature or a new ID such as `fan.boost_level` is needed, and records the decision in SPEC.md first.

Decision (SPEC.md §9): `fan.boost` stays the on/off switch for maximum fan speed on every brand. Two new range IDs, `fan.cpu_boost` and `fan.gpu_boost`, take 0–100 % (written to the driver as 0–255). Feature IDs are a fixed list without numbers while the number of fans differs per model, so each ID covers every fan whose driver label names that role and writes the same value to all of them.

## Sources

- [Documentation/admin-guide/laptops/alienware-wmi.rst](https://github.com/torvalds/linux/blob/master/Documentation/admin-guide/laptops/alienware-wmi.rst)
- [Documentation/wmi/devices/alienware-wmi.rst](https://github.com/torvalds/linux/blob/master/Documentation/wmi/devices/alienware-wmi.rst)
- [Documentation/ABI/testing/sysfs-platform-alienware-wmi](https://github.com/torvalds/linux/blob/master/Documentation/ABI/testing/sysfs-platform-alienware-wmi)
- [drivers/platform/x86/dell/alienware-wmi-wmax.c](https://github.com/torvalds/linux/blob/master/drivers/platform/x86/dell/alienware-wmi-wmax.c)

## Steps

- [x] Read the docs and `alienware-wmi-wmax.c` for the target kernel: profiles, G-Mode, the hwmon channels and where `fan*_boost` lives. Record it in the session log. Commit.
- [x] Decide the feature ID for the boost value (SPEC.md §9 first). Commit.
- [x] Dell plugin from the template: `VENDOR` (DMI `Alienware` and `Dell Inc.`), naming, product lines (Alienware, Dell G) in `devices.toml`. Commit.
- [x] Synthetic fixtures `dell/alienware-m16` and `dell/g15`. Test. Commit.
- [x] Fan boost backend, write manifest with the 0–100 % range (0–255 in the driver), tests for range and rejected values. Commit.
- [x] `docs/vendors/dell.md`, README and README.id.md support table, CHANGELOG, Indonesian strings. Commit.

## Done when

- Both fixtures show the power mode (with G-Mode where present), sensors and the fan boost per fan.
- Dell is listed as unverified.

## Session log

- 2026-12-04: package created (Phase 5).
- 2026-12-04: started. Research on `drivers/platform/x86/dell/alienware-wmi-wmax.c`, the admin guide, the WMI interface description and the hwmon ABI (torvalds/linux master, December 2026, plus tags v6.15 to v6.18 for the history):
  - Models: the AWCC part loads only for laptops in `awcc_dmi_table` (DMI substring match). Since Linux 6.18 (backported to stable) whole families match: `Alienware` with product names `Alienware m15/m16/m17/m18`, `x15/x16/x17`, `Area-51m`, `16 Aurora`, `16X Aurora`, `16 Area-51`, `18 Area-51`, and `Dell Inc.` with `Dell G15`, `Dell G16`, `G3`, `G5`. Older kernels listed single models (`Dell G15 5511`, `Alienware m16 R1`, ...). Other Dell laptops get nothing from this driver; `force_platform_profile=1` and `force_hwmon=1` exist for testing.
  - Power modes: `platform_profile` handler `alienware-wmi`. The firmware lists USTT profiles (`low-power`, `cool`, `quiet`, `balanced`, `balanced-performance`, `performance`) or legacy ones (`quiet`, `balanced`, `balanced-performance`, `performance`), never both. `custom` is always added; the legacy `/sys/firmware/acpi/platform_profile` refuses to write it, the class interface `/sys/class/platform-profile/platform-profile-*/profile` accepts it.
  - G-Mode: on models with the G-Mode quirk (Dell G15, G16, G3, G5, Alienware m16 R1 Intel, m18, x16, 16 Aurora, 16X Aurora, 16 and 18 Area-51) choosing `performance` switches to the G-Mode thermal profile and turns Game Shift on; any other profile turns it off. The m16 R1 AMD has no G-Mode (reverted in June 2025: lower power ceiling than plain performance). The G key changes Game Shift as well.
  - hwmon: device `alienware_wmi`, a child of the WMAX WMI device (`/sys/bus/wmi/devices/A70591CE-A997-11DA-B012-B622A1EF5492*/hwmon/hwmon<N>/`; the WMI device name gets a `-<n>` suffix on newer kernels). Up to six temperatures (`temp*_label` CPU, GPU, Front) and up to six fans (`fan*_input`, `fan*_label`, `fan*_min`, `fan*_max`, `pwm*_auto_channels_temp`), since Linux 6.16.
  - `fan<N>_boost` (custom hwmon attribute, one per fan, `fan1_boost` to `fan6_boost` since 6.16; the admin guide still says 1–4): 0 to 255, larger values are clamped; pwm ≈ base + boost / 255 × (max − base), so 0 is the firmware's own curve and 255 full speed. The driver stores the boost before suspend, sets 0, and restores it on resume. On some models it works reliably only in the `custom` profile.
  - Fan labels: Linux 6.16 used `Processor Fan`, `Video Fan`, `Independent Fan`, `Shared Fan`; since 6.17 the fan type decides: `CPU Fan`, `GPU Fan`, `PCI Fan`, `Mid Fan`, `Top Fan`, `Side Fan`, `U.2 Fan`, `Front Fan`, `Bottom Fan`, `Unknown Fan`.
  - Not used: debugfs (`system_description`, GPIO pins of the RGB controller), the legacy WMAX lighting, HDMI, amplifier and deep sleep attributes.
  - Also found: `dell-laptop` (Linux 6.12) gives Dell laptops `charge_types` (Trickle, Fast, Standard, Adaptive, Custom) and the start/stop thresholds where the firmware has them; the generic backends handle both.
- 2026-12-04: decision recorded in SPEC.md §9: `fan.boost` stays the on/off switch; new range IDs `fan.cpu_boost` and `fan.gpu_boost` in percent, one per fan role, because feature IDs are a fixed list without numbers.
- 2026-12-04: done.
  - Correction to the research above, checked against tags v6.18, v6.19 and v7.0: 6.18 matches the families (Alienware m15–m18, x15, x17, Area-51m, 16 Aurora; Dell G15, G16, G3, G5); x16, 16X Aurora and the 16 and 18 Area-51 came in 6.19; G-Mode on the m18 in 7.0.
  - Plugin `laptux/vendors/dell/` (DMI `Dell Inc.`, `Alienware`): naming ("G3 3590" becomes "Dell G3 3590"), Alienware and Dell G product lines, a dashboard warning when `alienware_wmi` is missing on those, and a Diagnostics note when the driver registered neither power modes nor fans (model not in its table).
  - G-Mode: one `[[device]]` in `devices.toml` names the `performance` choice "G-Mode" on the models with the driver's G-Mode quirk. For that, `devices.toml` match fields now take a list of patterns, and the string extractor reads model labels as well as notes.
  - `CpuFanBoost` and `GpuFanBoost` (stable, not persistent) on `fan<N>_boost` of the `alienware_wmi` hwmon device, found through `/sys/bus/wmi/devices/<WMAX GUID>*/hwmon/hwmon*`. Fans are grouped by the driver's labels of 6.17+ and 6.16; fans of one role get the same value, the highest is shown when they differ. The write manifest allows only `fan[1-6]_boost` there, values 0–100. The Devices page edits both with presets and applies them with one password prompt; CLI `laptux set fan.cpu_boost 50`.
  - Generic fixes found on the way: `low-power` and `quiet` offered together are now "Low power" and "Quiet" instead of "Quiet" twice; sensor readings that share a label get a number (the Performance page keyed its rows by label and showed only one); the `alienware_wmi` chip is named "Dell". HP: captures now include the hwmon `name` next to `pwm1_enable`, without which a recorded HP laptop lost its maximum fan speed setting.
  - Fixtures `dell/alienware-m16` (four fans) and `dell/g15` (power-profiles-daemon, `dell-laptop` charging), synthetic. Their tree contains the WMAX interface GUID in paths; it is the driver's constant, not a device ID. `tests/test_dell.py` (27 tests); 262 unit tests, `id.po` 475/475. Screenshots of the Devices, Performance and dashboard pages checked on both fixtures.
  - Still unverified. Worth checking on real hardware: the profile list of each model, whether the boost acts outside the `custom` mode, fan labels and counts on four-fan models, and whether the G key and Laptux stay in step.
  - Follow-ups: choosing the `custom` mode through the platform-profile class interface; fan curves (PK-X03).
