---
id: PK-X06
title: Gigabyte fan curves
size: S
status: todo
depends_on: [PK-X04]
---

# PK-X06: Gigabyte fan curves

## Scope

The fan curve of the out-of-tree gigabyte-laptop-wmi module (SPEC.md §16, stage 1), on AERO and AORUS laptops. The embedded controller runs the curve in `fan_mode` `3` (custom).

| What | Interface | Tier |
|---|---|---|
| Fan curve | `fan_curve_index` selects one of the 15 editable points; `fan_curve_data` takes speed × 256 + temperature (temperature 0–100 °C, speed 0–255); points never go down (module `USAGE.md`) | experimental (out-of-tree attributes, SPEC §9), so never `persistent` and never restored at boot (SPEC §10) |

- A point is written in two steps (index, then data), so the helper writes the points one by one and reads each back.
- To check in `aorus-laptop.c`: which of the 255 indices are the 15 editable ones, whether the curve survives a restart, and whether the fan mode has to be custom before or after writing.
- The manifest names only `fan_curve_index`, `fan_curve_data` and `fan_mode`, at either node path (`aorus_laptop` or `gigabyte_laptop`). `fan_custom_speed` and `debug_method` stay untouched.

## Sources

- [gigabyte-laptop-wmi](https://github.com/tangalbert919/gigabyte-laptop-wmi): `aorus-laptop.c`, `USAGE.md`, read at the time of the work.
- [docs/research/gigabyte.md](../../research/gigabyte.md), [docs/research/fan-curves.md](../../research/fan-curves.md), PK-V10.

## Steps

- [ ] Read `aorus-laptop.c` for the curve format, the editable indices and where the curve is kept; record it in the Log. Commit.
- [ ] Backend, manifest and helper tests; the `gigabyte/aorus-16x` fixture gains a curve. Commit.
- [ ] `docs/vendors/gigabyte.md`, CHANGELOG, Indonesian strings. Commit.

## Done when

- The curve can be set and read back on the fixture, behind Experimental features, and the editor of PK-X05 shows it when that package is done.

## Session log

- 2026-12-05: package created from the PK-X03 decision (SPEC.md §16).
