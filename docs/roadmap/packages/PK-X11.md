---
id: PK-X11
title: Fan curves on ThinkPad
size: S
status: todo
depends_on: [PK-X07]
---

# PK-X11: Fan curves on ThinkPad

## Scope

`thinkpad_acpi` as a loop interface of the fan curve service (PK-X07).

| What | Interface |
|---|---|
| Fan level | hwmon `pwm1` (0–255, mapped to the firmware's levels 0–7) with `pwm1_enable` `1` (manual) |
| Hand-back | `pwm1_enable` `2` (EC automatic) |
| Kernel watchdog | driver attribute `fan_watchdog` (1–120 s): without a fan write within the interval, the driver puts the fan back to a safe setting |

- Fan control works only with the module option `fan_control=1`. The user sets it; Laptux never sets module options (SPEC §10). Without it, the docs show how and the curve stays unavailable.
- The service arms the watchdog (for example 10 s) and writes within it, so the kernel recovers the fan even if the service and systemd fail.
- The firmware may reprogram the fan at any time (kernel docs), so the loop reads back. Dual-fan models share one control.

## Sources

- [Documentation/admin-guide/laptops/thinkpad-acpi.rst](https://github.com/torvalds/linux/blob/master/Documentation/admin-guide/laptops/thinkpad-acpi.rst) (fan control and the watchdog), [drivers/platform/x86/lenovo/thinkpad_acpi.c](https://github.com/torvalds/linux/blob/master/drivers/platform/x86/lenovo/thinkpad_acpi.c)
- [docs/research/fan-curves.md](../../research/fan-curves.md)

## Steps

- [ ] Read the docs and driver for the target kernel (modes per model, watchdog behaviour); record it in the Log. Commit.
- [ ] Loop interface with the watchdog, manifest, helper tests; the `lenovo/thinkpad-t14` fixture gains fan control. Commit.
- [ ] `docs/vendors/lenovo.md` (how to set `fan_control=1`), CHANGELOG, Indonesian strings. Commit.

## Done when

- The service runs a curve on the ThinkPad fixture with the watchdog armed and hands the fan back on stop.

## Session log

- 2026-12-05: package created from the PK-X03 decision (SPEC.md §16).
