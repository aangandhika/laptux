---
id: PK-V07
title: Huawei and Honor
size: S
status: done
depends_on: []
---

# PK-V07: Huawei and Honor

## Scope

Research first, then a small plugin. The mainline `huawei-wmi` driver offers battery charge thresholds and, on some models, Fn Lock.

| What | Interface | Feature ID |
|---|---|---|
| Charge thresholds | `charge_control_start_threshold`, `charge_control_end_threshold` on the battery | generic thresholds |
| Fn Lock | `/sys/devices/platform/huawei-wmi/fn_lock_state` | `keyboard.fn_lock` |

## Sources

- [drivers/platform/x86/huawei-wmi.c](https://github.com/torvalds/linux/blob/master/drivers/platform/x86/huawei-wmi.c) (there is no admin-guide page)

## Steps

- [x] Read `huawei-wmi.c` for the target kernel: the threshold attributes, the combined `charge_control_thresholds` file, Fn Lock, which models (DMI) are covered, and whether Honor laptops use the same driver. Record it. Commit.
- [x] Huawei plugin from the template (DMI `HUAWEI` and `HONOR`), synthetic fixtures `huawei/matebook-14` and `huawei/magicbook-x16`. Tests: thresholds through the generic backends. Commit.
- [x] Fn Lock backend if the driver exposes it, write manifest, tests. Commit.
- [x] `docs/vendors/huawei.md`, README and README.id.md support table, CHANGELOG, Indonesian strings. Commit.

## Done when

- The fixture shows both thresholds and, if the driver offers it, Fn Lock.
- Huawei is listed as unverified.

## Session log

- 2026-12-04: package created (Phase 5).
- 2026-12-04: started. Research on `drivers/platform/x86/huawei-wmi.c` (torvalds/linux master, December 2026) and its history:
  - The driver binds to Huawei's WMI interface (GUID `ABBC0F5B-8EA1-11D1-A000-C90629100000`), not to DMI, and creates the platform device `huawei-wmi`. Module `huawei_wmi`. DMI is only used for quirks (`sys_vendor` `HUAWEI`: MACH-WX9 resets the thresholds before turning protection off; the MateBook X reports brightness keys and has an EC mic-mute LED).
  - **Charge thresholds** since **Linux 5.5** (absent in v5.4): a battery hook adds `charge_control_start_threshold` and `charge_control_end_threshold`, and the platform device has `charge_control_thresholds` (`start end`). The driver only checks 0–100 per value, not start < end; writing one value keeps the other. `0 100` turns protection off. The battery attributes appear only when the firmware answers the threshold query.
  - **Fn Lock** since Linux 5.5: `/sys/devices/platform/huawei-wmi/fn_lock_state`, `0` or `1` (it reads `-1` when the firmware reports an undefined state). Newer models such as the MateBook 14 2024 (`FLMH-XX`) no longer answer the WMI call; since **Linux 7.3** the driver uses the ACPI methods `\GFRS`/`\SFRS` there (commit e8e52a2b5437). On older kernels these models have no `fn_lock_state`.
  - **Honor:** the 2025 HONOR MagicBook X14/X16 use the same driver (keys added in commit 5c72329716d0). HONOR laptops report DMI vendor `HONOR` (public dmidecode outputs: MagicBook 14 Pro `FMB-P` with family `HONOR MagicBook`, MagicBook Pro 16 2026 `XWC-P`); the MagicBook X16 2025 is `GOH-X` in a kernel audio quirk (`sound/soc/amd/yc/acp6x-mach.c`). Whether its firmware answers the threshold and Fn Lock calls is not known.
  - No power modes (no `platform_profile`) and no keyboard backlight control in this driver: the keyboard backlight keys are handled by the EC and ignored here.
  - Decisions: one plugin `huawei` for both brands (DMI `HUAWEI` and `HONOR`), thresholds through the generic backends, a Fn Lock backend on `fn_lock_state`, the driver files in `CAPTURE`, a hint when Fn Lock is missing on a kernel older than 7.3.
- 2026-12-04: done.
  - Plugin `laptux/vendors/huawei/` (DMI `HUAWEI` and `HONOR`): naming from `product_name` or `product_family` with the model code as machine type, `HuaweiFnLock` on `fn_lock_state` (only while it reads 0 or 1), the driver files in `CAPTURE`, and three checks: driver not loaded (dashboard, with a docs link), firmware without thresholds, Fn Lock on newer models before Linux 7.3 (dashboard).
  - Thresholds through the generic backends; the driver does not check start < stop, so the generic ordering matters here.
  - Fixtures `huawei/matebook-14` (FLMH-XX, Linux 7.3) and `huawei/magicbook-x16` (HONOR GOH-X, Linux 7.0), synthetic. `tests/test_huawei.py` (13 tests); 190 unit tests, GUI smoke test 26/26, `id.po` 434/434.
  - Docs: `docs/vendors/huawei.md`, README and README.id.md, ARCHITECTURE, CHANGELOG.
  - Still unverified. Worth checking on real hardware: whether HONOR MagicBooks answer the threshold and Fn Lock calls, and the DMI fields of MateBooks (`product_family` in the MateBook 14 fixture is illustrative).
