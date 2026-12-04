# Lenovo test hardware

Real-hardware notes for Lenovo laptops, as SPEC.md §9 requires before a model may be marked `verified`. Never add serial numbers, UUIDs or MAC addresses here.

## IdeaPad Gaming 3 15ACH6 (the maintainer's laptop)

**Status: unverified.** Not tested on Linux yet. The test on AnduinOS 2.0 (Ubuntu 26.04 base, Linux 7.0) is still to do.

| Field | Value | Source |
|---|---|---|
| Model | IdeaPad Gaming 3 15ACH6 | maintainer |
| Machine type, BIOS, EC | to be recorded on Linux (`cat /sys/class/dmi/id/{product_name,bios_version,ec_firmware_release}`) | |

### What to expect

- `ideapad_laptop` provides Conservation mode through `charge_types` (Linux 6.17+) and Rapid Charge (Linux 6.19+, if the firmware reports it). Linux 7.0 has both.
- Power modes come from `platform_profile` (DYTC), usually through power-profiles-daemon.
- Fn Lock, Always-on USB and the keyboard backlight through `ideapad_laptop`.
- No MUX switch: the built-in screen always runs on the AMD GPU (the `devices.toml` note).
- The `ideapad-gaming-3` fixture models this laptop; it is synthetic until the capture below replaces it.

### Test on AnduinOS

**With the test kit:** `python3 tools/hardware_test.py --lang id` covers the CLI checks below and asks the rest; `--after-reboot` and `--suspend` cover the restore checks. It runs from a live session too (without installing), except the reboot checks. Its `summary.md` has the table fields above, `checks.md` the results, and the capture is in the same folder.

Without the kit, follow [docs/testing/manual-checklist.md](../testing/manual-checklist.md), sections 1–4 and 6. Then:

1. Record the machine type, BIOS and EC versions above.
2. `laptux report --capture ~/`, check the archive with `tar -tzvf`, and add it as `tests/fixtures/sysfs/lenovo/ideapad-gaming-3-real/` with `synthetic = false`.
3. Mark the model verified only if section 4 of the checklist passed.

### Results

None yet.
