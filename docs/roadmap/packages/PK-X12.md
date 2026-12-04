---
id: PK-X12
title: Fan curves on HP OMEN and Victus
size: S
status: blocked
depends_on: [PK-X07]
---

# PK-X12: Fan curves on HP OMEN and Victus

## Scope

`hp-wmi` manual fan mode as a loop interface of the fan curve service (PK-X07). **Blocked until a hardware report from a Victus S or OMEN board with fan control is in `docs/hardware/`** (SPEC.md §16 rejects curves on HP boards without one).

| What | Interface |
|---|---|
| Fan speed | `pwm1_enable` `1` (manual) with `pwm1` (CPU fan) and `pwm2` (GPU fan), only on boards with a fan table |
| Hand-back | `pwm1_enable` `2` (automatic) |

- The kernel keeps the speed between the fan's minimum and maximum RPM and sends the setting again every 90 seconds, so a manual speed outlives a stopped service; the hand-back must set `pwm1_enable` `2`.
- Experimental (SPEC §17), like the Maximum fan speed switch of PK-V02, which writes `pwm1_enable` `0`; decide how the two interact.
- PK-V02 never writes manual mode; this package changes that, so the write manifest gains `pwm1` and `pwm2` of the same hwmon device.

## Sources

- [drivers/platform/x86/hp/hp-wmi.c](https://github.com/torvalds/linux/blob/master/drivers/platform/x86/hp/hp-wmi.c): `hp_wmi_apply_fan_settings`, `hp_wmi_hwmon_write`, `KEEP_ALIVE_DELAY_SECS`
- PK-V02, [docs/research/fan-curves.md](../../research/fan-curves.md)

## Steps

- [ ] With the hardware report: check which boards have the fan table and how the manual speed behaves; record it in the Log. Commit.
- [ ] Loop interface, manifest, helper tests; the `hp/victus-16-d1` fixture gains manual fan control. Commit.
- [ ] `docs/vendors/hp.md`, CHANGELOG, Indonesian strings. Commit.

## Done when

- The service runs a curve on the HP fixture behind Experimental features and sets `pwm1_enable` `2` on stop.

## Session log

- 2026-12-05: package created from the PK-X03 decision (SPEC.md §16), blocked until an HP hardware report exists.
