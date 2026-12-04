# Research: software fan curves

Roadmap package PK-X03, December 2026. What Linux offers for fan curves on the laptops Laptux supports, how existing tools do it, what goes wrong, and the decision the maintainer approved. No real hardware was used. Every claim comes from the kernel source and documentation (torvalds/linux master), the tools' own repositories and the systemd documentation, read on 2026-12-05.

## Summary

- **Two kinds of fan control exist.** Some firmware runs a curve itself: software writes the points once and the fan keeps following them, whether or not any program runs. Elsewhere software can only set a speed, so a curve needs a program that reads temperatures and sets speeds in a loop.
- **A loop is the risky kind.** When the program stops or crashes, the fan stays at the last speed it set on every loop interface except ThinkPads, whose driver has a watchdog. On HP's boards the kernel even sends the manual speed again every 90 seconds. A fan held at a low speed under load lets the laptop heat up until the firmware's own protection throttles or shuts it down.
- **Firmware-held curves need no daemon.** ASUS offers them in the mainline kernel (`asus-wmi` custom fan curves), Gigabyte through its out-of-tree module. They fit Laptux's current model: the helper writes once, like any other setting, and the restore unit applies them again at boot and after resume.
- **Decision** (approved by the maintainer on 2026-12-05, both stages): first the firmware-held curves, without a daemon; then a small root service for loop-only interfaces, with the safety model below. See [SPEC.md §16](../../SPEC.md#16-keputusan-arsitektur).

## The hwmon interface

`Documentation/ABI/testing/sysfs-class-hwmon` and `Documentation/hwmon/sysfs-interface.rst`:

| Attribute | Meaning |
|---|---|
| `pwmN` | Fan speed, 0–255 |
| `pwmN_enable` | `0` no control (full speed), `1` manual (`pwmN` applies), `2` and up automatic (driver-specific) |
| `pwmN_auto_pointM_temp`, `pwmN_auto_pointM_pwm` | A curve the chip runs itself, where the driver offers it |
| `fanN_target` | Target speed in RPM, where the driver offers it |

## Interfaces per vendor

| Vendor | Driver, interface | Kind | Tier in Laptux | When the controlling program stops |
|---|---|---|---|---|
| ASUS | `asus-wmi`, hwmon device `asus_custom_fan_curve`: 8 points per fan (`pwmN_auto_point[1-8]_temp` and `_pwm`) for the CPU, GPU and middle fan; `pwmN_enable` `1` custom curve, `2` firmware curve, `3` firmware curve and reset the points to the factory curve | Firmware curve | stable | Nothing changes: the firmware keeps the curve |
| Gigabyte AERO, AORUS | gigabyte-laptop-wmi (out of tree): 15 editable points; `fan_curve_index` selects one, `fan_curve_data` takes speed × 256 + temperature (module `USAGE.md`); used in `fan_mode` `3` (custom) | Firmware curve | experimental | Nothing changes. Whether the curve survives a restart is not checked yet |
| Dell Alienware, G | `alienware-wmi`: `fanN_boost` raises the firmware curve (PK-V03, done) | Firmware curve plus an offset | stable | Nothing changes |
| HP Victus S, OMEN with board data | `hp-wmi`: `pwm1_enable` `1` (manual) with `pwm1` (CPU fan) and `pwm2` (GPU fan), only on boards with a fan table; the kernel keeps the speed between the fan's minimum and maximum RPM | Manual speed | experimental (SPEC §17) | The kernel sends the last manual speed again every 90 seconds (`KEEP_ALIVE_DELAY_SECS`), so it holds until the mode changes |
| Acer Predator, Nitro | `acer-wmi` (Linux 6.19+): `pwm1_enable` and `pwm2_enable` `1` (custom speed) with `pwm1`/`pwm2` | Manual speed | stable | Holds |
| Framework | `cros_ec_hwmon`: `pwmN` (EC fan duty) and `pwmN_enable` (EC automatic fan control on or off) | Manual speed | stable | Holds. The EC returns to automatic control during suspend and the driver sets the manual speed again on resume |
| Lenovo Legion | `lenovo-wmi-other`: `fanX_target` (RPM, `0` automatic) | Manual target | stable | Holds |
| ThinkPad | `thinkpad_acpi`, only with the module option `fan_control=1`: `pwm1` (0–255, mapped to the firmware's levels 0–7), `pwm1_enable` `0` full speed, `1` manual, `2` EC automatic; driver attribute `fan_watchdog` (1–120 s, `0` off) | Manual level | stable | With the watchdog armed, the driver puts the fan back to a safe setting when no fan write came within the interval |
| MSI | `msi-ec` (out of tree): fan modes only. `advanced` runs a 6-level table stored in the EC, but the driver has no attribute to change it | No curve interface in the driver | — | — |

Notes:

- **ASUS.** The kernel refuses to turn on a curve whose temperatures or speeds go down from one point to the next. Writing any point turns the curve off until `pwmN_enable` is set to `1` again, and **changing the power mode turns every custom curve off**, back to the firmware's curve for the new mode. asusd keeps one curve per power mode (D-Bus interface `xyz.ljones.FanCurves`: `SetFanCurve`, `SetProfileFanCurveEnabled`, `FanCurveData`, `SetCurvesToDefaults`) and applies it again on every mode change.
- **ThinkPad.** Fan control needs a module option that Laptux does not set (SPEC §10), and the docs warn that the firmware may reprogram the fan at any time. The watchdog is the only safety net inside a kernel driver among these interfaces, and it stays armed only while fan writes keep coming.
- **No interface, no curve.** Writing embedded controller registers directly is forbidden for Laptux (SPEC §10), so laptops without one of the drivers above get no curve.

## Existing tools

| Tool | How | On stop or crash |
|---|---|---|
| fancontrol (lm-sensors) | A shell daemon over hwmon `pwmN`, configured by `pwmconfig` | On SIGTERM, SIGINT, SIGHUP and SIGQUIT, and when it cannot read a temperature or fan or write a speed, it restores each `pwmN_enable` as it was before; if that fails it sets full speed (`pwmN_enable=0`, else `pwmN=255`). A crash or SIGKILL leaves the last speed |
| CoolerControl | A system daemon with a web UI and a desktop app, over hwmon, liquidctl and GPU interfaces | Not checked in detail |
| NBFC-Linux | Reads and writes embedded controller registers through `ec_sys`, `acpi_ec` or `/dev/port`, from per-model configs | Raw EC access, which SPEC §10 forbids for Laptux |
| asusctl / asusd | Firmware fan curves through `asus-wmi`, one per power mode | The firmware keeps them |

Any of them next to a Laptux curve would fight over the same fans, so the conflict list (PK-X02) would name them.

## Failure modes

1. **The controller stops** (crash, kill, update, out of memory): the fan holds its last manual speed. Low speed plus load is the dangerous case.
2. **A temperature cannot be read** (driver reload, suspend, a sensor that returns errors): a loop that keeps the old speed is blind.
3. **Suspend and resume:** firmware and drivers may reset the fan mode (Framework's EC does, ASUS turns curves off on a mode change); a loop has to notice and apply its speed again or give control back.
4. **Two controllers** (Laptux and fancontrol, CoolerControl, NBFC or asusd) undo each other.
5. **Firmware override:** the EC may change the fan on its own (ThinkPads document it), so a loop cannot assume its value sticks.
6. **Bad curves:** too slow at high temperatures, or going down; the ASUS driver refuses curves that go down, other interfaces have no such check.

## Decision

Proposed in PK-X03 and approved by the maintainer on 2026-12-05, both stages. SPEC.md §16 holds the binding text.

**Stage 1, no daemon: firmware-held curves.** A curve editor (a GUI page and `laptux` commands) that writes the points once through the helper, with the same manifest and validation rules as any other setting:

- ASUS custom fan curves through `asus-wmi` (stable), or through asusd's `xyz.ljones.FanCurves` when asusd runs (SPEC §16 already says Laptux goes through asusd). Without asusd, the curve is a `persistent` setting: the restore unit applies it after the power mode at boot and after resume (SPEC §11.6), and Laptux applies it again after its own mode changes. A mode change from a key or another tool falls back to the firmware's curve, which is safe, and Laptux shows that the curve is off.
- Gigabyte's curve table through gigabyte-laptop-wmi (experimental, after the module source confirms the format and the editable indices).
- Validation in Laptux, also where the kernel has none: points must not go down, and a floor at high temperatures (for example at least 40 % from 70 °C and full speed from 90 °C). "Back to the firmware curve" is always one click away.

**Stage 2: a small service for loop-only interfaces** (HP manual mode, Acer, Framework, Lenovo `fanX_target`, ThinkPad), with this safety model:

- A systemd service that runs only while the user has a curve turned on, not a permanent daemon and not a D-Bus service. It reads a root-owned curve file that the helper wrote after validating it, and resolves fans and sensors from the same manifests; it never takes paths from a user.
- On every stop, including a crash: `ExecStopPost=` hands each fan back to the firmware (`pwmN_enable` to automatic, `fanX_target` to `0`). systemd runs it also when the service exited unexpectedly or failed to start. A hung loop misses its `WATCHDOG=1` ping, `WatchdogSec=` kills it, and the same `ExecStopPost=` runs before `Restart=` starts it again.
- Before suspend the fans go back to the firmware; after resume the service starts over.
- Inside the loop: a sensor that fails, a temperature above a ceiling, or a speed the driver did not take hands the fan to the firmware and stops controlling it until the user turns the curve on again.
- On ThinkPads the driver's watchdog is armed (for example 10 s), so the kernel recovers the fan even if everything above fails.
- It refuses to start next to fancontrol, CoolerControl, NBFC or thinkfan (the conflict list).
- What stays uncovered: if the whole system hangs, no process runs, and the fan keeps its last speed on every interface except the ThinkPad watchdog and HP's keep-alive (which then keeps a manual speed). The floor in the curve validation limits how slow that speed can be.

**Rejected:** a permanent root daemon that always runs; raw embedded controller access (NBFC's approach); a curve loop in the GUI or tray process, which stops whenever the user logs out or the app crashes; curves on HP boards without a hardware report (SPEC §17 keeps HP fan control experimental).

**Follow-up packages** ([roadmap](../roadmap/README.md)): stage 1 is PK-X04 (curve model and ASUS firmware curves), PK-X05 (the editor in the GUI) and PK-X06 (Gigabyte, experimental); stage 2 is PK-X07 (the service) and one package per loop interface: PK-X08 Framework, PK-X09 Lenovo Legion, PK-X10 Acer, PK-X11 ThinkPad and PK-X12 HP, which waits for a hardware report.

## Sources

- Linux kernel, torvalds/linux master (December 2026): `Documentation/ABI/testing/sysfs-class-hwmon`, `Documentation/hwmon/sysfs-interface.rst`, `Documentation/admin-guide/laptops/thinkpad-acpi.rst`, `Documentation/wmi/devices/lenovo-wmi-other.rst`, `drivers/platform/x86/asus-wmi.c` (`fan_curve_validate`, `fan_curve_enable_store`, `throttle_thermal_policy_write`), `drivers/platform/x86/hp/hp-wmi.c` (`hp_wmi_apply_fan_settings`, `KEEP_ALIVE_DELAY_SECS`), `drivers/platform/x86/acer-wmi.c`, `drivers/hwmon/cros_ec_hwmon.c` (suspend and resume), `drivers/platform/x86/lenovo/thinkpad_acpi.c`.
- systemd: `systemd.service(5)` (`ExecStopPost=`, `WatchdogSec=`), `sd_notify(3)` (`WATCHDOG=1`).
- [lm-sensors](https://github.com/lm-sensors/lm-sensors) `prog/pwm/fancontrol`; [nbfc-linux](https://github.com/nbfc-linux/nbfc-linux) README; [CoolerControl](https://gitlab.com/coolercontrol/coolercontrol) README; [asusctl](https://gitlab.com/asus-linux/asusctl) `asusd/src/ctrl_fancurves.rs`; [gigabyte-laptop-wmi](https://github.com/tangalbert919/gigabyte-laptop-wmi) `USAGE.md`.
- Earlier Laptux research: PK-V02 (hp-wmi), PK-V03 (alienware-wmi), PK-V04 (acer-wmi), PK-V08 (cros_ec), [PK-V09](gigabyte.md) (gigabyte-laptop-wmi).
