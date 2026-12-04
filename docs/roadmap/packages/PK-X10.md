---
id: PK-X10
title: Fan curves on Acer Predator and Nitro
size: S
status: todo
depends_on: [PK-X07]
---

# PK-X10: Fan curves on Acer Predator and Nitro

## Scope

`acer-wmi` (Linux 6.19+) as a loop interface of the fan curve service (PK-X07).

| What | Interface |
|---|---|
| Fan speed | `pwm1` (CPU fan), `pwm2` (GPU fan) with `pwmN_enable` `1` (custom speed) |
| Hand-back | `pwmN_enable` `2` (automatic) |

- The Maximum fan speed switch (`fan.boost`, PK-V04) writes `pwmN_enable` `0`. Decide how the two interact: turning on the boost pauses the curve, or the switch is hidden while a curve runs.
- The manifest of `TurboFans` names only `pwm1_enable` and `pwm2_enable`; the curve adds `pwm1` and `pwm2` of the same hwmon device.
- Linuwu-Sense's `fan_speed` (experimental) stays a separate setting.

## Sources

- [drivers/platform/x86/acer-wmi.c](https://github.com/torvalds/linux/blob/master/drivers/platform/x86/acer-wmi.c)
- PK-V04, [docs/research/fan-curves.md](../../research/fan-curves.md)

## Steps

- [ ] Read the driver for the target kernel (range of `pwmN`, models); decide the boost interplay; record it in the Log. Commit.
- [ ] Loop interface, manifest, helper tests; the `acer/predator-helios-16` fixture gains fan speeds. Commit.
- [ ] `docs/vendors/acer.md`, CHANGELOG, Indonesian strings. Commit.

## Done when

- The service runs a curve on the Acer fixture, hands both fans back on stop, and never fights the Maximum fan speed switch.

## Session log

- 2026-12-05: package created from the PK-X03 decision (SPEC.md §16).
