---
id: PK-V09
title: Gigabyte and AORUS (research spike)
size: S
status: in-progress
depends_on: []
---

# PK-V09: Gigabyte and AORUS (research spike)

## Scope

A research spike. The result is a report, not code: what Linux can control on Gigabyte and AORUS laptops today, and whether a package is worth planning.

Known so far: the mainline `gigabyte-wmi` driver only reports temperatures through hwmon, and it matches desktop mainboards by DMI. Laptop features (power modes, charge limits, fans) are unknown.

## Sources

- [drivers/platform/x86/gigabyte-wmi.c](https://github.com/torvalds/linux/blob/master/drivers/platform/x86/gigabyte-wmi.c)
- Out-of-tree projects, forum threads and ACPI dumps found at the time of the work (cite each).

## Steps

- [x] Check `gigabyte-wmi` for laptop DMI matches and whether any mainline driver covers Gigabyte or AORUS laptops. Commit the notes.
- [ ] Search for out-of-tree drivers and user reports (charge limit, power modes, fans). Record sources and findings. Commit.
- [ ] Write `docs/research/gigabyte.md`: what works, what does not, and a proposal (a new package file, or "not now"). Commit.

## Done when

- `docs/research/gigabyte.md` exists with sources, and the roadmap either has a new package or says why not.

## Session log

- 2026-12-04: package created (Phase 5).
- 2026-12-04: started. The mainline kernel (torvalds/linux master, December 2026):
  - `drivers/platform/x86/gigabyte-wmi.c` is a **mainboard** temperature driver ("Gigabyte WMI temperature driver"). It binds to the WMI GUID `DEADBEEF-2001-0000-00A0-C90629100000` and reports up to six temperatures as hwmon `gigabyte_wmi`. Its DMI allowlist, removed in 2023 (commit 6f37c0343137), only ever listed desktop boards (B450, B550, B650, B660, X570, Z490, Z690 and others). Nothing for laptops.
  - No platform driver for Gigabyte, AERO or AORUS laptops exists, and no patch for one was found on the platform-driver-x86 list.
  - Gigabyte laptops do appear in quirk tables: `drivers/input/serio/i8042-acpipnpio.h` matches DMI `sys_vendor` `GIGABYTE` (M912, Spring Peak, T1005, P35 v2), so laptops report `GIGABYTE` as vendor.
  - So on mainline a Gigabyte laptop gets only what any laptop gets: battery status, power-profiles-daemon (CPU energy preference), CPU/GPU/SSD hwmon sensors. No charge limit, no firmware power modes, no fan control.
