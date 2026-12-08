# Lenovo test hardware

Real-hardware notes for Lenovo laptops, as SPEC.md §9 requires before a model may be marked `verified`. Never add serial numbers, UUIDs or MAC addresses here.

## IdeaPad Gaming 3 15ACH6 (the maintainer's laptop)

**Status: unverified.** First run on 9 December 2026 with the test kit: the seven settings Laptux finds match the laptop, and what the run found is fixed (PRs #30 and #31). Still to do before `verified`: the rerun with those fixes, Rapid Charge from the app, the reboot and suspend checks, and the uninstall (see [Still to do](#still-to-do)).

| Field | Value | Source |
|---|---|---|
| Machine type (DMI `product_name`) | `82K2` | test kit, 2026-12-09 |
| Model (`product_version`, `product_family`) | `IdeaPad Gaming 3 15ACH6` | same |
| SKU | `LENOVO_MT_82K2_BU_idea_FM_IdeaPad Gaming 3 15ACH6` | same |
| Board | `LNVNB161216`, version `SDK0T76494 WIN` | same |
| BIOS | `H3CN32WW(V2.02)`, 2022-02-23, release 1.32 | same |
| EC firmware release | `1.32` | same |
| CPU, GPUs | AMD Ryzen 5 5600H with Radeon graphics (`amdgpu`), NVIDIA GeForce RTX 3050 Mobile (GA107M, `nvidia`) | same, `lspci` |
| Battery | `BAT1`, SMP `L20M3PC2`, 45 Wh design, 39.9 Wh full (89 %), 240 cycles | same |
| Distribution | AnduinOS 2.0.6 (Ubuntu 26.04 base), installed, GNOME on Wayland, Secure Boot off | same |
| Kernel | `7.0.0-48-generic` | same |
| Laptux | 0.2.0, `.deb` built from `374e65a` | same |
| Fixture | [`tests/fixtures/sysfs/lenovo/ideapad-gaming-3-real/`](../../tests/fixtures/sysfs/lenovo/ideapad-gaming-3-real/), also the demo profile `ideapad-gaming-3-real` | `laptux report --capture` |

### What Linux 7.0 offers on this laptop

- **`ideapad_laptop`** (`VPC2004:00`) has `fn_lock`, `fan_mode` and `conservation_mode`, nothing else: no `usb_charging` (Always-on USB), no `camera_power` and no `touchpad`. `conservation_mode` is deprecated ("see charge_types"); Laptux uses `charge_types`.
- **Charging:** `BAT1/charge_types` reads `Fast Standard [Long_Life]`, so Rapid Charge, Standard and Conservation mode.
- **No keyboard backlight control.** The kernel logs "Unknown keyboard type: 1" and "Keyboard backlight control not available": there is no `kbd_backlight` LED, so Laptux shows no keyboard backlight setting. The Esc LED is `platform::fnlock`.
- **Power modes:** "DYTC interface is not available". The firmware profile comes from `lenovo-wmi-gamezone` instead (`low-power balanced performance custom`), and power-profiles-daemon runs on top of it (`amd_pstate` and `platform_profile`), so Laptux uses power-profiles-daemon. `lenovo-wmi-other` loads but has no fan targets, so there are no fan curves.
- **Touchpad:** an I2C HID touchpad (`MSFT0002:00 04F3:31AD`), switched through GNOME, since the EC has no touchpad switch.
- **Graphics:** no MUX switch (the `devices.toml` note). `prime-select` offers `on-demand`, `nvidia` and `intel`, where `intel` means the integrated GPU, AMD here.
- **Battery names as bytes:** the firmware hands over the maker and model as hex text (`0x4C 0x32 0x30 …`, upower shows the same). Laptux decodes it to "SMP L20M3PC2".

### Results (9 December 2026)

`python3 tools/hardware_test.py --lang id`: 30 passed, 9 failed, 4 skipped. Settings Laptux found, all `stable`:

| Setting | Backend | Value | Result |
|---|---|---|---|
| `battery.charge_mode` | `power_supply: charge_types` | conservation (`standard`, `conservation`, `rapid`) | In the app: one password prompt, Cancel brings the old value back, the pages say "Conservation mode", and charging stops with the status saying the battery rests. `laptux rapid off` leaves Conservation mode on. `laptux set` timed out (see below). |
| `power.profile` | power-profiles-daemon | balanced (`power-saver`, `balanced`, `performance`) | Each mode set from the CLI; Fn+Q shows in the app within seconds. |
| `gpu.mode` | `prime-select` | on-demand | Not changed (it needs a reboot). |
| `keyboard.fn_lock` | `ideapad_laptop: fn_lock` | off | Fn+Esc changes `fn_lock` and the Esc LED, and the app's switch followed within 3 s on the second try. `laptux set` timed out. |
| `input.touchpad` | GNOME (gsettings) | enabled | Turning it off left the laptop without a pointer: fixed, see below. |
| `audio.mic_mute` | PipeWire / PulseAudio | off | Not tested: the touchpad was off at that step. |
| `fan.mode` | `ideapad_laptop: fan_mode` | `0`, Super silent (`0`, `1`, `2`, `4`) | Not tried in this run. |

Also passed: the install (helper mode 755, `laptux-restore.service` enabled), CLI exit codes 3 and 4, the Performance page refresh, no CPU use from the tray, every page, a narrow window, keyboard-only use, screen reader names, the Battery page against `upower -d`, the status texts, the "No MUX switch" note in Diagnostics, Copy report, the firmware update check, the tray menu, start at login, Indonesian and Arabic (right to left), and the themes.

What failed, and what came of it:

- **Six `laptux set` checks timed out** (exit 124 after 300 s): every `laptux set` from a terminal opens its own password window (polkit keeps the authorisation per calling process; the app asks once), and the windows opened behind the terminal. Not a hardware problem. The kit now says when a password window opens and what to do after a timeout (PR #30).
- **Touchpad lock-out:** with no mouse at hand there was no way to click it back on. The app now asks "Keep this change?" and turns the touchpad back on after 15 seconds (PR #30), confirmed on this laptop.
- **Fn+Esc:** the switch was waiting for an unanswered password window; it worked when tried again.
- **System → Backends** is a read-only list by design; the kit's question now says so.
- **Kernel log:** a kernel warning at boot (about 6 s in, while `amdgpu`, `nvidia_modeset` and `kvm_amd` were loading) was kept only in part, its module list. The kit now keeps the headline of kernel warnings too.

Skipped: the NVIDIA "Sleeping"/"Active" line (no game run), "My device" without "Demo mode" (not watched), the keyboard backlight hotkey and Always-on USB (not on this laptop; the kit no longer asks about settings a laptop does not have).

### Still to do

1. Run the kit again with the current `main`: `python3 tools/hardware_test.py --lang id`. It now also tries the fan modes (except Dust cleaning) and asks whether Super silent is quieter than Efficient thermal dissipation.
2. In the app: Rapid Charge turns Conservation mode off; mic mute; "My device" without "Demo mode"; the NVIDIA line while `nvidia-smi` runs.
3. Conservation mode from a battery below 60 %: where does charging stop?
4. `--after-reboot` and `--suspend`; then the uninstall, section 6 of [docs/testing/manual-checklist.md](../testing/manual-checklist.md).
5. Mark the model verified only if section 4 of the checklist passes.

Without the kit, follow [docs/testing/manual-checklist.md](../testing/manual-checklist.md), sections 1–4 and 6, and record the results here.
