---
id: PK-X05
title: Fan curve editor in the GUI
size: M
status: todo
depends_on: [PK-X04]
---

# PK-X05: Fan curve editor in the GUI

## Scope

An editor for the curves of PK-X04, used later by PK-X06 and the fan curve service packages too (SPEC.md §16).

- **Where:** the Cooling group of the Devices page gets one row per curve ("CPU fan curve: Custom" or "Firmware curve") that opens the editor. Hidden where no curve backend exists; the Experimental badge for experimental backends.
- **Editing:** a graph of the points with the current temperature and fan speed marked, and the same points as a list of spin rows, so the editor works with the keyboard and a screen reader.
- **Presets** derived from the factory curve (quieter, factory, cooler), validation messages before Apply (the rules of PK-X04), one password prompt per Apply (`apply_many`), and **Back to the firmware curve** with one click.
- **Live updates:** a change from the CLI, asusd or a power mode key shows on every open window without a reload.

## Sources

- GTK 4 and libadwaita documentation for custom drawing (`Gtk.DrawingArea` or a widget snapshot) and accessibility, checked with Context7 at the time of the work.
- PK-X04's value and validation rules; `laptux/ui/widgets.py` (`FanBoostBinding`, `ThresholdBinding`) as patterns.

## Steps

- [ ] Check the drawing and accessibility APIs with Context7; decide the layout (dialog or page) and record it in the Log. Commit.
- [ ] Editor with the list of points, presets, validation messages and Back to the firmware curve. Unit tests for presets and validation. Commit.
- [ ] Graph with the current temperature and speed; live updates. GUI smoke test: open, edit, Apply, back to the firmware curve on the ASUS fixture. Commit.
- [ ] Screenshots (`make screenshots`), docs, README and README.id.md, CHANGELOG, Indonesian strings. Commit.

## Done when

- The editor works in demo mode on the ASUS fixture and passes the GUI smoke test, locally and in CI.
- A curve can be edited with the keyboard alone.

## Session log

- 2026-12-05: package created from the PK-X03 decision (SPEC.md §16).
