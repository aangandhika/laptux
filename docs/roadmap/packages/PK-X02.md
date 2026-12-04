---
id: PK-X02
title: Conflicts with other tools
size: S
status: done
depends_on: []
---

# PK-X02: Conflicts with other tools

## Scope

Several tools write the same settings as Laptux and undo each other's changes. Detect them and say so in the Diagnostics page, on the dashboard and in `laptux status`.

Already detected in v1: TLP charge thresholds (with `tlp.service` active), TLP together with power-profiles-daemon, GNOME battery extensions, UPower "Preserve Battery Health" (`core/doctor.py`), and MControlCenter (MSI plugin). To add:

| Tool | What it changes | How to detect |
|---|---|---|
| auto-cpufreq | CPU governor and EPP, sometimes charge thresholds | service active, config file |
| asusd / supergfxd | ASUS charge limit, power mode, GPU mode | D-Bus name owned or service active |
| TLP (other settings) | platform profile, USB autosuspend | `/etc/tlp.conf` settings |
| system76-power, tuned without ppd | power profiles | service active |
| power-profiles-daemon and tuned-ppd both installed | power profiles | both services |

## Sources

- The configuration documentation of each tool, read at the time of the work.
- `laptux/core/doctor.py` and `laptux/vendors/msi/support.py` for the existing checks.

## Steps

- [x] Move the existing conflict checks into one place (`core/conflicts.py`) with a common shape (tool, what it changes, how to fix). No behaviour change; tests. Commit.
- [x] Add the tools in the table, each with a test using a fixture file or demo value. Commit.
- [x] Show conflicts on the dashboard (`doctor.notices()`) and in `laptux status`. Tests and GUI smoke test. Commit.
- [x] Docs (`docs/vendors/generic.md`), README troubleshooting, CHANGELOG, Indonesian strings. Commit.

## Done when

- Every tool in the table is detected on a fixture and named with a concrete fix.
- `laptux status` and the dashboard show active conflicts.

## Session log

- 2026-12-04: package created (Phase 5).
- 2026-12-04: started. The tools, read in their repositories the same day:
  - **TLP** (linrunner/TLP, 1.11.0 of 2026-11-12): since 1.10 it has profiles (`TLP_PROFILE_AC/BAT`, `PRF`/`BAL`/`SAV`), and its defaults set `platform_profile` per profile (`PLATFORM_PROFILE_ON_PRF/BAL/SAV`; formerly `PLATFORM_PROFILE_ON_AC/BAT`). Charge thresholds are `START_CHARGE_THRESH_BAT<n>`/`STOP_CHARGE_THRESH_BAT<n>`. **tlp-pd** (`tlp-pd.service`) owns the D-Bus names `org.freedesktop.UPower.PowerProfiles` and `net.hadess.PowerProfiles`, the ones power-profiles-daemon owns: with tlp-pd running, Laptux's power mode goes through TLP and does not conflict.
  - **auto-cpufreq** (AdnanHodzic/auto-cpufreq): `auto-cpufreq.service`, configuration `/etc/auto-cpufreq.conf` with `[charger]`/`[battery]` sections. `platform_profile = …` (with `enforce_platform_profile`, which keeps restoring it) and `enable_thresholds = true` with `start_threshold`/`stop_threshold`. Its README asks to mask power-profiles-daemon.
  - **TuneD** (redhat-performance/tuned): `tuned.service` conflicts in systemd with TLP, auto-cpufreq and power-profiles-daemon. `tuned-ppd.service` owns the same D-Bus names as power-profiles-daemon.
  - **system76-power** (pop-os/system76-power): `com.system76.PowerDaemon.service` (alias `system76-power.service`), bus name `com.system76.PowerDaemon`.
  - **asusd / supergfxd** (asusctl): `asusd.service`, `supergfxd.service`.
- 2026-12-04: step 1 done. `laptux/core/conflicts.py` holds the four existing checks (TLP thresholds, UPower "Preserve Battery Health", GNOME battery extensions, TLP with power-profiles-daemon) with the same wording. Service states come from one `systemctl is-active` call; files are read through `SysfsRoot`; on recorded laptops the demo store answers (`service:<unit>`, `upower:ChargeThresholdEnabled`), so the checks are now tested on fixtures. MControlCenter stays in the MSI plugin (core has no brand names).
- 2026-12-04: done.
  - `laptux/core/conflicts.py`: `Conflict(tool, features, title, detail, level)`, `unit_states()` (one `systemctl is-active` and one `is-enabled` call, the demo store on fixtures) and `find(detected, slow)`. New checks: TLP setting `platform_profile` without tlp-pd, auto-cpufreq (with power-profiles-daemon, `platform_profile`, `enable_thresholds`), TuneD without tuned-ppd, power-profiles-daemon and tuned-ppd both enabled, system76-power, asusd, supergfxd (only where Laptux offers the GPU mode). Daemons that own the power-profiles D-Bus service are not conflicts: Laptux goes through them.
  - Shown as dashboard cards (`doctor.notices()`, warnings only, with a link to `generic.md#conflicts-with-other-tools`), in `laptux status` ("Other tools that change these settings", `conflicts` in `--json`) and in Diagnostics.
  - `tests/test_conflicts.py` (20 tests) and a GUI smoke check; 221 unit tests, GUI smoke test 27/27, `id.po` 457/457.
  - Docs: `docs/vendors/generic.md` (a table of every check), README troubleshooting, ARCHITECTURE, CHANGELOG.
  - Left out on purpose: D-Bus name ownership (the service state is enough and needs no extra query), USB autosuspend (no Laptux setting touches it), MControlCenter (stays in the MSI plugin).
