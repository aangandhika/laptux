# ASUS test hardware

Real-hardware notes for ASUS laptops, as SPEC.md §9 requires before a model may be marked `verified`. Never add serial numbers, UUIDs or MAC addresses here.

## Vivobook 16 V3607VU (a user's laptop)

**Status: unverified.** This is the first report from a real ASUS laptop: one screenshot of the "My device" page, taken by a user on 16 December 2026 and passed on by the maintainer. It shows what Laptux read, not what it changed. The user compared the readings with sysfs and found them identical, battery included. No setting was seen being written, and nothing was checked after a reboot or a resume.

| Field | Value | Source |
|---|---|---|
| Model, as Laptux names it | ASUS Vivobook 16 V3607VU | screenshot, 2026-12-16 |
| Machine type (DMI `board_name`) | `V3607VU` | same |
| BIOS | `V3607VU.303` | same |
| Discrete GPU | NVIDIA GeForce RTX 4050 Max-Q / Mobile (AD107M) | same |
| Battery | health 88 % ("Good"), 25 cycles | same |
| Distribution | Omarchy (Arch Linux base, Hyprland) | same |
| Install method | most likely `install.sh`: the user suggested an AUR package because Arch users trust pacman more than a script that writes to `/usr` | the user's message, 2026-12-16 |
| Kernel, Laptux version, asusd | not known | |

### What the screenshot shows

| On the page | Reading | What it confirms |
|---|---|---|
| Header | "ASUS Vivobook 16 V3607VU", machine type `V3607VU`, the BIOS version and the distribution | `support.describe_device()` names this model correctly from its DMI. |
| Battery | 82 %, "Limit 80%", "Plugged in, not charging", "The battery reached its charge limit", 0 W | The values match sysfs (the user's check). Laptux reads a stop limit of 80 % (`battery.charge_end_threshold`), and the firmware holds the battery there: with the charger in, it does not charge. The screenshot does not show who set the limit. |
| Power mode | Quiet, Balanced and Performance, with Performance chosen | Three modes are offered and the current one is read. The backend is not shown: asusd, power-profiles-daemon and `platform_profile` all show their lowest mode as Quiet. |
| GPU line | NVIDIA AD107M, "Active" in green | The state of the discrete GPU is read, and green is the right colour with the charger in. |
| Quick settings | Keyboard backlight "Low"; Mute microphone off | A keyboard backlight with levels is found (most likely the LED `asus::kbd_backlight`), and so is the microphone switch. |
| Sidebar | My device, Battery, Performance, Devices, System, BIOS settings, Settings | The BIOS settings page appears only when `/sys/class/firmware-attributes` has entries. On ASUS laptops they come from `asus-armoury`, which suggests Linux 6.19 or newer (not confirmed). |

The app also ran on Hyprland; the only earlier report, from the IdeaPad Gaming 3, was on GNOME.

### Still to check before `verified`

- Changing the charge limit (60, 80 and 100) in the app and with `laptux set battery.charge_end_threshold`: one password prompt, `charge_control_end_threshold` follows, and charging stops at the limit.
- Each power mode from the app, and from the laptop's own key if it has one.
- The keyboard backlight levels and the microphone switch.
- The charge limit after a reboot and a resume: `laptux-restore.service` writes it back, or asusd when it runs (see [docs/vendors/asus.md](../vendors/asus.md#settings)).
- Whether asusd runs (Laptux then goes through it), the kernel version, and `laptux doctor`.
- `laptux report --capture` for a real fixture under `tests/fixtures/sysfs/asus/`.

The test kit, `python3 tools/hardware_test.py --lang id`, covers most of this on any brand: power modes and keyboard backlight from the command line, then the questions in the app, reboot and resume. Its command-line check of the charge limit exists only for MSI so far, so on this laptop the app question covers the charge limit. Without the kit, follow [docs/testing/manual-checklist.md](../testing/manual-checklist.md), sections 1–3 and 6.
