---
id: PK-X09
title: Fan curves on Lenovo Legion
size: S
status: todo
depends_on: [PK-X07]
---

# PK-X09: Fan curves on Lenovo Legion

## Scope

`lenovo-wmi-other` as a loop interface of the fan curve service (PK-X07).

| What | Interface |
|---|---|
| Fan speed | `fanX_target` (target RPM), within `fanX_min` and `fanX_max` (LENOVO_FAN_TEST_DATA) |
| Hand-back | `fanX_target` `0` (automatic) |

- Targets are rounded down to a multiple of `fanX_div`; reading `fanX_target` returns the last value written, not what the fan does, so the loop checks `fanX_input`.
- To check: which kernel added these attributes and which models have them (Legion, LOQ, IdeaPad Gaming?).
- The speed is in RPM, so the curve's percent maps onto the range `fanX_min` to `fanX_max`.

## Sources

- [Documentation/wmi/devices/lenovo-wmi-other.rst](https://github.com/torvalds/linux/blob/master/Documentation/wmi/devices/lenovo-wmi-other.rst), [drivers/platform/x86/lenovo/wmi-other.c](https://github.com/torvalds/linux/blob/master/drivers/platform/x86/lenovo/wmi-other.c)
- [docs/research/fan-curves.md](../../research/fan-curves.md)

## Steps

- [ ] Read the driver for the target kernel: since when, which models, rounding; record it in the Log. Commit.
- [ ] Loop interface, manifest, helper tests; the `lenovo/legion-5` fixture gains fan targets. Commit.
- [ ] `docs/vendors/lenovo.md` (fan curves instead of the LenovoLegionLinux pointer where supported), README FAQ, CHANGELOG, Indonesian strings. Commit.

## Done when

- The service runs a curve on the Legion fixture and sets `fanX_target` to `0` on stop.

## Session log

- 2026-12-05: package created from the PK-X03 decision (SPEC.md §16).
