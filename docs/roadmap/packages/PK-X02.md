---
id: PK-X02
title: Conflicts with other tools
size: S
status: todo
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

- [ ] Move the existing conflict checks into one place (`core/conflicts.py`) with a common shape (tool, what it changes, how to fix). No behaviour change; tests. Commit.
- [ ] Add the tools in the table, each with a test using a fixture file or demo value. Commit.
- [ ] Show conflicts on the dashboard (`doctor.notices()`) and in `laptux status`. Tests and GUI smoke test. Commit.
- [ ] Docs (`docs/vendors/generic.md`), README troubleshooting, CHANGELOG, Indonesian strings. Commit.

## Done when

- Every tool in the table is detected on a fixture and named with a concrete fix.
- `laptux status` and the dashboard show active conflicts.

## Session log

- 2026-12-04: package created (Phase 5).
