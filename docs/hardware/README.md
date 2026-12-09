# Real-hardware reports

What Laptux did on real laptops. A vendor or model may be marked `verified` only with a report here (SPEC.md §9); everything else is `unverified`, built from kernel documentation, driver code and synthetic fixtures.

| File | Laptops | Status |
|---|---|---|
| [lenovo.md](lenovo.md) | IdeaPad Gaming 3 15ACH6 (the maintainer's) | unverified: three runs, suspend, reboot, uninstall and reinstall checks passed on AnduinOS 2.0.6 (Linux 7.0) on 9 December 2026, with the real fixture `ideapad-gaming-3-real`; the Conservation mode stop level to do |
| [msi.md](msi.md) | Katana GF66 12UE (the maintainer's) | unverified: not tested on Linux yet |

A report lists the model, BIOS and EC versions, the distribution and kernel, which settings work, and what failed, following [docs/testing/manual-checklist.md](../testing/manual-checklist.md). Attach the fixture from `laptux report --capture` when you can, or run the test kit, `python3 tools/hardware_test.py`, which collects all of it (with the capture) and walks you through the checklist.

Never write serial numbers, UUIDs, MAC addresses or asset tags here.

Not the maintainer? Use the [hardware report form](https://github.com/aangandhika/laptux/issues/new?template=hardware_report.yml); maintainers copy confirmed reports into these files.
