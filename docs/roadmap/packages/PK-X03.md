---
id: PK-X03
title: Software fan curves
size: L
status: in-progress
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

- [ ] Survey: interfaces per vendor, existing tools and their failure modes. Write `docs/research/fan-curves.md`. Commit.
- [ ] Architecture decision in SPEC.md §16 (daemon or not, safety model), as a proposal for the maintainer. Commit. **Stop and wait for approval.**
- [ ] Only after approval: split the remaining work into new packages (for example the daemon, the GUI curve editor, one package per vendor interface) and add them to the roadmap. Commit.

## Done when

- The research document and the decision exist, and the maintainer approved or rejected the decision.
- If approved, the follow-up packages are in the roadmap.

## Session log

- 2026-12-04: package created (Phase 5).
