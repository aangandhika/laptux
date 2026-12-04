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

- [ ] Check `gigabyte-wmi` for laptop DMI matches and whether any mainline driver covers Gigabyte or AORUS laptops. Commit the notes.
- [ ] Search for out-of-tree drivers and user reports (charge limit, power modes, fans). Record sources and findings. Commit.
- [ ] Write `docs/research/gigabyte.md`: what works, what does not, and a proposal (a new package file, or "not now"). Commit.

## Done when

- `docs/research/gigabyte.md` exists with sources, and the roadmap either has a new package or says why not.

## Session log

- 2026-12-04: package created (Phase 5).
