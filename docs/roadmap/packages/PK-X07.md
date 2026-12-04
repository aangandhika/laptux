---
id: PK-X07
title: Fan curve service
size: L
status: todo
depends_on: [PK-X04, PK-X05]
---

# PK-X07: Fan curve service

## Scope

Stage 2 of the fan curve decision (SPEC.md §16): a small systemd service that runs a curve loop for fans that only take a speed. This package builds the service and its safety model; each fan interface comes in its own package (PK-X08 to PK-X12).

- **Runs only while a curve is on.** Not a permanent daemon and not a D-Bus service. The helper starts and stops it (pkexec, polkit); it starts at boot only while a curve is on.
- **Curve file:** root-owned, written by the helper after validation (PK-X04 rules). It holds feature IDs and points, never paths; the service resolves fans and sensors from the manifests itself.
- **Loop:** read the curve's temperature, interpolate, write the speed, read it back, ping the watchdog. Some hysteresis so the fan does not hunt.
- **Hand-back:** `ExecStopPost=` gives every fan back to the firmware (`pwmN_enable` automatic, `fanN_target` 0) after any stop, including a crash or a failed start. `Type=notify` with `WatchdogSec=` kills a hung loop; `Restart=on-failure` starts it again after the hand-back.
- **Safety checks:** a sensor that cannot be read, a temperature above a ceiling, or a speed the driver did not take hands the fan back and stops controlling it until the user turns the curve on again; the status says why.
- **Suspend:** fans go back to the firmware before suspend, the loop starts over after resume (check the systemd docs for the right hook).
- **Conflicts:** refuses to start while fancontrol, CoolerControl, NBFC or thinkfan is active (`core/conflicts.py`).
- **Live updates:** the GUI and the tray show whether the service runs and why it stopped, without a reload.
- **Tier:** decide with the maintainer at the start whether loop curves begin as experimental until a hardware report confirms the safety model on a real laptop.

## Sources

- systemd: `systemd.service(5)` (`ExecStopPost=`, `WatchdogSec=`, `Restart=`), `sd_notify(3)` (`WATCHDOG=1`), `systemd.special(7)` (`sleep.target`), read at the time of the work.
- [Documentation/hwmon/sysfs-interface.rst](https://github.com/torvalds/linux/blob/master/Documentation/hwmon/sysfs-interface.rst)
- [docs/research/fan-curves.md](../../research/fan-curves.md) (failure modes, fancontrol's restore logic as a reference).

## Steps

- [ ] Design note in the Log: unit options, curve file location and format, start and stop through the helper, suspend hook, the tier answer from the maintainer. Commit.
- [ ] Loop core (interpolation, hysteresis, safety checks) against simulated sysfs with a fake clock, on a test-only synthetic hwmon fixture. Tests for every failure path. Commit.
- [ ] Hand-back command for `ExecStopPost=` and the helper; manifest rules; helper tests for every refusal (SPEC §10). Commit.
- [ ] systemd unit, start and stop through the helper, suspend handling, conflict refusal, packaging in the `.deb`. Tests. Commit.
- [ ] GUI and CLI: turn a loop curve on and off, live status. GUI smoke test. Commit.
- [ ] Docs (ARCHITECTURE, a fan curve section in `docs/vendors/generic.md`, README, README.id.md, CHANGELOG, Indonesian strings). Commit.

## Done when

- The service runs the test interface in the tests, and every stop and failure path hands the fans back.
- The installed unit passes `systemd-analyze verify` and is never active when no curve is on.

## Session log

- 2026-12-05: package created from the PK-X03 decision (SPEC.md §16).
