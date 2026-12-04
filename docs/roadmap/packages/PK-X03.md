---
id: PK-X03
title: Software fan curves
size: L
status: done
depends_on: []
---

# PK-X03: Software fan curves

## Scope

Fan curves controlled by software: read temperatures, set fan speeds in a loop. v1 deliberately has no background daemon (SPEC.md §3, §16), so this package starts with research and an architecture decision, and writes code only after the maintainer approved that decision.

Questions the decision has to answer:

- A root daemon (systemd service) or something smaller? What happens when it crashes or is stopped: the fans must fall back to firmware control.
- Which interfaces: hwmon `pwmN`/`pwmN_enable` (HP Victus S, Dell, Lenovo through `lenovo-wmi-other`, MSI through msi-ec `advanced` fan mode) or vendor fan tables written once (no loop)?
- Safety limits: minimum speeds, temperature ceilings, sensor failure handling.
- How it coexists with tools such as fancontrol, NBFC and asusctl fan curves.

## Sources

- hwmon sysfs ABI: [Documentation/hwmon/sysfs-interface.rst](https://github.com/torvalds/linux/blob/master/Documentation/hwmon/sysfs-interface.rst)
- [Documentation/wmi/devices/lenovo-wmi-other.rst](https://github.com/torvalds/linux/blob/master/Documentation/wmi/devices/lenovo-wmi-other.rst), [Documentation/admin-guide/laptops/alienware-wmi.rst](https://github.com/torvalds/linux/blob/master/Documentation/admin-guide/laptops/alienware-wmi.rst)
- Existing projects (fancontrol from lm-sensors, NBFC-Linux, asusctl fan curves, MControlCenter), read at the time of the work.

## Steps

- [x] Survey: interfaces per vendor, existing tools and their failure modes. Write `docs/research/fan-curves.md`. Commit.
- [x] Architecture decision in SPEC.md §16 (daemon or not, safety model), as a proposal for the maintainer. Commit. **Stop and wait for approval.**
- [x] Only after approval: split the remaining work into new packages (for example the daemon, the GUI curve editor, one package per vendor interface) and add them to the roadmap. Commit.

## Done when

- The research document and the decision exist, and the maintainer approved or rejected the decision.
- If approved, the follow-up packages are in the roadmap.

## Session log

- 2026-12-04: package created (Phase 5).
- 2026-12-05: survey written to [docs/research/fan-curves.md](../../research/fan-curves.md), from the kernel source (asus-wmi, hp-wmi, cros_ec_hwmon, thinkpad_acpi, lenovo-wmi-other docs), lm-sensors fancontrol, asusd `ctrl_fancurves.rs`, msi-ec, NBFC-Linux and the systemd docs. Findings:
  - Firmware-held curves (no loop needed): ASUS `asus_custom_fan_curve` (mainline, 8 points, the kernel refuses curves that go down; a power mode change turns the curve off), Gigabyte's 15-point table (out of tree, format not checked), and Dell's `fanN_boost` (done in PK-V03).
  - Loop-only interfaces: HP `pwm1`/`pwm2` in manual mode (the kernel resends the speed every 90 s), Acer `pwmN` (6.19+), Framework `pwmN` (the EC returns to automatic in suspend, the driver restores manual on resume), Lenovo `fanX_target`, ThinkPad `pwm1` (needs `fan_control=1`; the only one with a kernel watchdog). After a crash every one of them except the ThinkPad keeps the last speed.
  - The scope's guesses corrected: Dell has a boost on top of the firmware curve, not a manual speed; msi-ec's `advanced` mode runs a table stored in the EC that the driver cannot change, so MSI gets no curve.
  - fancontrol restores the fans on signals and read or write errors, but not after SIGKILL or a crash. NBFC-Linux writes EC registers directly (forbidden, SPEC §10).
- 2026-12-05: decision proposed in SPEC.md §16 ("USULAN PK-X03"): stage 1 writes firmware-held curves once through the helper (ASUS stable, or through asusd; Gigabyte experimental), no daemon; stage 2, only after a separate approval, a systemd service for loop-only interfaces that runs only while a curve is on, with `ExecStopPost=` handing fans back to the firmware, `WatchdogSec=`, suspend handling, sensor and ceiling checks, the ThinkPad watchdog and the conflict list. Status `blocked`: **waiting for the maintainer to approve or reject**. No code until then; the old "no system daemon" decision stays in force meanwhile.
- 2026-12-05: **the maintainer approved both stages** ("setuju tahap 1 dan 2"). SPEC.md §16 now records the decision, and the work is split into PK-X04 to PK-X12 (SPEC §17, `docs/roadmap/README.md`): stage 1 is PK-X04 (curve model and ASUS), PK-X05 (GUI editor) and PK-X06 (Gigabyte, experimental); stage 2 is PK-X07 (the service and its safety model) and one package per loop interface, PK-X08 Framework, PK-X09 Lenovo Legion, PK-X10 Acer, PK-X11 ThinkPad and PK-X12 HP, which stays `blocked` until an HP hardware report exists. Vendor pages and backend comments that pointed at PK-X03 now name the package for their interface. Package done.
