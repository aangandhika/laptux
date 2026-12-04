---
id: PK-X04
title: Fan curve model and ASUS firmware curves
size: M
status: done
depends_on: []
---

# PK-X04: Fan curve model and ASUS firmware curves

## Scope

Stage 1 of the fan curve decision (SPEC.md §16, research in [docs/research/fan-curves.md](../../research/fan-curves.md)): curves that the firmware runs, written once through the helper. No daemon. This package adds the curve value to the feature model, the validation, the ASUS backends and the CLI. The GUI editor is PK-X05.

| What | Interface | Feature ID |
|---|---|---|
| CPU, GPU and middle fan curves | `asus-wmi`, hwmon device `asus_custom_fan_curve`: `pwmN_auto_point[1-8]_temp` (°C) and `pwmN_auto_point[1-8]_pwm` (0–255), `pwmN_enable` `1` custom curve, `2` firmware curve, `3` firmware curve and factory points | to decide in step 1, for example `fan.cpu_curve`, `fan.gpu_curve`, `fan.mid_curve` (one per fan role, like `fan.cpu_boost`) |
| The same through asusd | D-Bus `xyz.ljones.FanCurves` (`FanCurveData`, `SetFanCurve`, `SetProfileFanCurveEnabled`, `SetCurvesToDefaults`): one curve per power mode | the same IDs, with `via` asusd |

To settle in the package:

- **The value.** A curve is a list of (temperature °C, speed %) points, or `firmware` for the firmware's own curve. A text form for the CLI, the helper and `state.json` (for example `30:0,40:10,…,90:100`). Record it in SPEC.md §9.
- **Validation** in core and again in the helper (SPEC §10): exactly the number of points the hardware has, temperatures and speeds that never go down (the kernel checks this too, Laptux refuses before writing), ranges from the hardware, and a floor at high temperatures. Pick the floor from the factory curves of the fixtures and the asusctl defaults, for example at least 40 % from 70 °C and 100 % from 90 °C.
- **Writes.** The kernel turns a curve off whenever a point is written and whenever the power mode changes. The backend writes all points, then `pwmN_enable` `1`, then reads back. The curve is `persistent`: the restore unit applies the power mode first and the curves after it (SPEC §11.6), and Laptux applies them again after its own power mode changes. A mode change from a key or another tool falls back to the firmware curve, which is safe; Laptux shows "Firmware curve".
- **asusd.** When it runs, go through it, per power mode (SPEC §16); never write `asus_custom_fan_curve` then. Hands-off when asusd is active but does not answer (PK-V05).
- **Manifest.** Only `pwm[1-3]_enable` and `pwm[1-3]_auto_point[1-8]_{temp,pwm}` of the hwmon device named `asus_custom_fan_curve`.
- **Live state.** The GUI shows whether a custom curve or the firmware curve is active and updates without a reload; editing comes in PK-X05.

## Sources

- [drivers/platform/x86/asus-wmi.c](https://github.com/torvalds/linux/blob/master/drivers/platform/x86/asus-wmi.c): `fan_curve_validate`, `fan_curve_enable_store`, `fan_curve_get_factory_default`, `throttle_thermal_policy_write`
- [Documentation/hwmon/sysfs-interface.rst](https://github.com/torvalds/linux/blob/master/Documentation/hwmon/sysfs-interface.rst)
- [asusctl](https://gitlab.com/asus-linux/asusctl) `asusd/src/ctrl_fancurves.rs` and the `rog-profiles` crate (curve format, defaults), read at the time of the work.
- [docs/research/fan-curves.md](../../research/fan-curves.md)

## Steps

- [x] Settle the value, its text form and the feature IDs; add them to SPEC.md §9 and the feature model, with parsing and validation in core. Tests. Commit.
- [x] Synthetic fixtures: `asus/rog-zephyrus-g14` gains `asus_custom_fan_curve` with factory curves, and the fake D-Bus gains `xyz.ljones.FanCurves`; new `asus/tuf-gaming-a15` without asusd. Tests. Commit.
- [x] ASUS backends through sysfs (helper, manifest, read-back) and through asusd; hands-off when asusd does not answer. Helper tests for every refusal. Commit.
- [x] Persistence: restore after the power mode at boot and after resume, and again after Laptux's own power mode change. Tests. Commit.
- [x] CLI (`laptux get`, `laptux set`, `laptux status`) and the live curve state in the GUI; `docs/vendors/asus.md`, README, README.id.md, CHANGELOG, Indonesian strings. Commit.

## Done when

- On the ASUS fixture a curve can be set, read back and restored after a power mode change, through sysfs and through asusd.
- Curves that go down, leave the hardware's ranges or fall below the floor are refused by core and by the helper, with tests.
- The docs explain what happens on a power mode change.

## Session log

- 2026-12-05: package created from the PK-X03 decision (SPEC.md §16).
- 2026-12-05: step 1. Sources read: asus-wmi.c (`fan_curve_validate`, `fan_curve_write`, `fan_curve_copy_from_buf`, `throttle_thermal_policy_write`, `asus_hotk_resume`), asusctl 6.3.8 (`asusd/src/ctrl_fancurves.rs`, `rog-profiles`). Decisions:
  - Feature IDs `fan.cpu_curve`, `fan.gpu_curve`, `fan.mid_curve`, kind `curve`, value `laptux.core.curves.Curve`; text `firmware` or `TEMP:SPEED,…` (the CLI also takes asusctl's `30c:0%`). The widest 8-point text is 63 characters, inside the helper's 64.
  - Checks in `curves.check()`, used by the feature and again by the manifest (`values = "curve"`, temperatures in the rule's range): point count, 0–120 °C, 0–100 %, nothing goes down, floor 20 % from 80 °C and 40 % from 90 °C (speed of the last point at or below; 0 below the first). No factory curve was found published; the floor is kept low so that the example curve in asusctl's tests (`…79c:31%,89c:49%,99c:56%,109c:58%`) passes. A hardware report with `laptux get fan.cpu_curve` would confirm it.
  - Percent to raw: asus-wmi sends the firmware `100 × raw / 255` rounded down and shows factory values as `255 × percent / 100` rounded down, so Laptux writes `ceil(255 × percent / 100)` and reads `round(raw × 100 / 255)`; every percent survives both ways (tested).
  - `model.REAPPLY_AFTER`: curves are written after `power.profile`; `registry.follow_ups()` gives the remembered curves to write again after a power mode write, `registry.needs_write()` lets a backend ask to be rewritten at restore (`Feature.write_again`), because asus-wmi keeps its own enabled flag and does not rewrite curves on resume.
- 2026-12-05: steps 2 to 4.
  - Fixtures: `asus/rog-zephyrus-g14` gains the `asus_custom_fan_curve` node (CPU and GPU, illustrative factory points shown as asus-wmi shows them, `255 × percent / 100`) and asusd's `FanCurveData` answer; new `asus/tuf-gaming-a15` without asusd or power-profiles-daemon, so the demo shows the helper path.
  - Backends in `laptux/vendors/asus/fancurves.py`. Without asusd: the helper writes the eight points (pwm first, as asusctl does), then `pwmN_enable` 1, and reads it back; `firmware` writes 2 (keeps the points). With asusd: `FanCurveData`/`SetFanCurve` of `xyz.ljones.FanCurves` through `busctl --json=short`, as the user, for the current power mode; the CurveData signature comes from asusd's answer (`(sayayb)`, FanCurvePU is a string in asusctl 6.3.8) and the fan field is sent back as asusd wrote it. Hands-off when asusd runs but does not answer.
  - Write manifest: per fan, only `pwmN_enable` and `pwmN_auto_point[1-8]_{temp,pwm}` under `/sys/devices/platform/asus-nb-wmi/hwmon/hwmon*`, curves checked again (`values = "curve"`, 0–120 °C).
  - Persistence: the curve is persistent; `write_again` makes restore write a custom curve every time (boot and the resume hook), never a remembered `firmware`. `power.profile` itself is not persistent in Laptux, and the restore unit already runs `After=power-profiles-daemon.service`, so a mode that ppd applies at boot comes before the curves. After a power mode change through the helper, the helper writes the remembered curves again; after one through power-profiles-daemon or asusd, `privileged.apply_many` adds them to its helper call (the GUI's single changes now go through it too). Both only while restoring is on.
  - Diagnostics: the asusctl notices now say that the fan curves go through asusd.
- 2026-12-05: step 5 and done. CLI: `laptux list` shows the curve format, `laptux status` the points under a custom curve, `--help` the three IDs. GUI: a read-only row per curve in the Cooling group of the Devices page ("Firmware curve" or "Custom curve" with its points), refreshed with the other values every 3 s, so a change from the CLI, asusd or a power mode key shows without a reload (checked under Xvfb on the TUF profile). Docs: `docs/vendors/asus.md` (Fan curves), README and README.id.md, CHANGELOG, ARCHITECTURE; Indonesian strings complete (582/582). The GUI smoke test now waits for the window to rebuild after the experimental and language switches instead of a fixed 1.5 s, which failed on a busy machine. Not done here: per-mode curves without asusd, and editing in the app (PK-X05).
