---
id: PK-V07
title: Huawei and Honor
size: S
status: in-progress
depends_on: []
---

# PK-V07: Huawei and Honor

## Scope

Research first, then a small plugin. The mainline `huawei-wmi` driver offers battery charge thresholds and, on some models, Fn Lock.

| What | Interface | Feature ID |
|---|---|---|
| Charge thresholds | `charge_control_start_threshold`, `charge_control_end_threshold` on the battery | generic thresholds |
| Fn Lock | `huawei-wmi` platform attribute (name to confirm) | `keyboard.fn_lock` |

## Sources

- [drivers/platform/x86/huawei-wmi.c](https://github.com/torvalds/linux/blob/master/drivers/platform/x86/huawei-wmi.c) (there is no admin-guide page)

## Steps

- [ ] Read `huawei-wmi.c` for the target kernel: the threshold attributes, the combined `charge_control_thresholds` file, Fn Lock, which models (DMI) are covered, and whether Honor laptops use the same driver. Record it. Commit.
- [ ] Huawei plugin from the template (DMI `HUAWEI`; Honor if the driver covers it), synthetic fixture `huawei/matebook-14`. Tests: thresholds through the generic backends. Commit.
- [ ] Fn Lock backend if the driver exposes it, write manifest, tests. Commit.
- [ ] `docs/vendors/huawei.md`, README and README.id.md support table, CHANGELOG, Indonesian strings. Commit.

## Done when

- The fixture shows both thresholds and, if the driver offers it, Fn Lock.
- Huawei is listed as unverified.

## Session log

- 2026-12-04: package created (Phase 5).
