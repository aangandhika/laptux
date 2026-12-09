---
id: PK-X13
title: Charge to full while off
size: S
status: done
depends_on: []
---

# PK-X13: Charge to full while off

## Scope

A charging mode such as Lenovo's Conservation mode lives in the firmware and holds while the laptop is off. On Windows the user has to turn it off before every shutdown to get a full battery, and turn it on again afterwards. The maintainer asked for Laptux to do that by itself on Linux (9 December 2026, right after the IdeaPad Gaming 3 15ACH6 was verified).

- A switch on the Battery page, "Charge to full while off", off by default (the maintainer: users who want the limit to hold while off simply leave it off), shown where `battery.charge_mode` offers `standard` and a limiting mode. Turning it on shows a warning that explains what it does and what it costs; it turns on only after "Turn On".
- At a power off (not a reboot, halt or suspend) the helper writes `standard` and remembers the limiting mode in `state.json` → `lifted`. The next restore puts it back, even with restoring turned off.
- `battery.charge_mode` only. Start/stop thresholds stay as they are (SPEC.md §11.6).

## Sources

- systemd.service(5): `Type=oneshot` with `RemainAfterExit=yes` may have no `ExecStart=` and only `ExecStop=` (checked with `systemd-analyze verify` on systemd 259).
- systemd.special(7) and `systemctl list-jobs`: a power off queues a start job for `poweroff.target`; a reboot queues `reboot.target`.
- `laptux/backends/generic/battery.py` for the `charge_types` tokens and their Laptux values.

## Steps

- [x] `laptux/core/offcharge.py`, `state.json` keys `full_charge_off` and `lifted`, helper commands `set-full-charge-off on|off` and `shutdown`, restore puts lifted values back. Tests (`tests/test_offcharge.py`). Commit.
- [x] `laptux-shutdown.service` in the Makefile, the `.deb`, the RPM, the Arch package and `install.sh`; the kit checks that it is active. Commit.
- [x] The switch on the Battery page, the GUI smoke test, Indonesian strings. Commit.
- [x] The warning before it turns on (shut down only, battery wear at 100 %, dual boot, forced power off), asked for by the maintainer. GUI smoke test 40/40. Commit.
- [x] SPEC.md §11.6, §13, §16 and §17, docs, CHANGELOG. Commit.
- [x] Real hardware: shut down the IdeaPad Gaming 3 with Conservation mode on and the charger in, then start it: the battery is above 60 % and Conservation mode is on again (`docs/hardware/lenovo.md`).

## Done when

- A power off with the switch on lifts the mode, a reboot does not, and the next start puts the mode back, on a fixture.
- The real-hardware check above is recorded in `docs/hardware/lenovo.md`.

## Session log

- 2026-12-09: package created and built in one session (branch `feat/full-charge-when-off`). 429 unit tests, GUI smoke test 41/41 (with the warning), `id.po` 590/590. The code is done; the package stays `in-progress` until the real-hardware check, which waits for the maintainer to shut the laptop down with the charger in.
- 2026-12-09: first real shut down on the IdeaPad Gaming 3: nothing was lifted (still 60 % after an hour). Both Laptux units had an ordering cycle with power-profiles-daemon, which this system orders after `multi-user.target`, and systemd dropped them; `laptux-restore.service` had never run at boot either. Fixed on branch `fix/systemd-ordering-cycle` (`tests/test_units.py`, `docs/hardware/lenovo.md`). The real-hardware step is still open.
- 2026-12-09: done. With PR #38 installed, two shut downs lifted Conservation mode, the battery charged from 60 % to 94 % while off, and both starts put Conservation mode back (journal lines in `docs/hardware/lenovo.md`).
