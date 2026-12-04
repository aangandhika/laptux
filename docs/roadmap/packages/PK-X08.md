---
id: PK-X08
title: Fan curves on Framework
size: S
status: todo
depends_on: [PK-X07]
---

# PK-X08: Fan curves on Framework

## Scope

`cros_ec_hwmon` as a loop interface of the fan curve service (PK-X07).

| What | Interface |
|---|---|
| Fan speed | `pwmN` (EC fan duty, 0–255) with `pwmN_enable` `1` (manual) |
| Hand-back | `pwmN_enable` `2` (EC automatic fan control) |

- The driver offers `pwmN_enable` only when the EC supports automatic fan control commands (version 2); elsewhere no curve.
- The EC returns to automatic control during suspend and the driver restores the manual duty on resume; the service hands the fans back before suspend anyway.
- Tier as decided in PK-X07; the interface itself is mainline.

## Sources

- [drivers/hwmon/cros_ec_hwmon.c](https://github.com/torvalds/linux/blob/master/drivers/hwmon/cros_ec_hwmon.c) (which kernel added fan control, suspend and resume)
- PK-V08, [docs/research/fan-curves.md](../../research/fan-curves.md)

## Steps

- [ ] Read the driver for the target kernel: since when, which ECs, values; record it in the Log. Commit.
- [ ] Loop interface, manifest, helper tests; the `framework/laptop-13-amd` fixture gains fan control. Commit.
- [ ] `docs/vendors/framework.md`, CHANGELOG, Indonesian strings. Commit.

## Done when

- The service runs a curve on the Framework fixture and hands the fan back on stop.

## Session log

- 2026-12-05: package created from the PK-X03 decision (SPEC.md §16).
