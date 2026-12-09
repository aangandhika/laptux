# Lenovo test hardware

Real-hardware notes for Lenovo laptops, as SPEC.md §9 requires before a model may be marked `verified`. Never add serial numbers, UUIDs or MAC addresses here.

## IdeaPad Gaming 3 15ACH6 (the maintainer's laptop)

**Status: verified** (9 December 2026). Three runs of the test kit, then the suspend, reboot, uninstall and Conservation mode checks, all on 9 December 2026:

- The six settings Laptux offers match the laptop.
- Every check of the third run passed.
- Conservation mode came back after a suspend and a reboot, and stopped charging at 60 %.
- Charge to full while off: Conservation mode was lifted at the shut down, the battery charged from 60 % to 94 % while off, and Conservation mode was back on at the start. After the reboot it was the firmware that kept it: `laptux-restore.service` did not run at boot then ([Restore at boot never ran](#restore-at-boot-never-ran-9-december-2026), fixed).
- The uninstall and the reinstall passed.

What the runs found is fixed (PRs #30 to #33 and #35). Section 4 of [docs/testing/manual-checklist.md](../testing/manual-checklist.md) passed: the items it lists that this laptop does not have (Always-on USB, fan mode, the camera switch) do not show in Laptux.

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
- **Fan mode does nothing:** `fan_mode` takes every value, but reads `0` (Super silent) again right after `1` or `4` was written, still after 8 seconds. The firmware ignores it, and the fans follow the power mode (Fn+Q). Laptux hides Fan mode on this model (`disable` in `laptux/vendors/lenovo/devices.toml`).
- **Charging:** `BAT1/charge_types` reads `Fast Standard [Long_Life]`, so Rapid Charge, Standard and Conservation mode.
- **No keyboard backlight control.** The kernel logs "Unknown keyboard type: 1" and "Keyboard backlight control not available": there is no `kbd_backlight` LED, so Laptux shows no keyboard backlight setting. The Esc LED is `platform::fnlock`.
- **Power modes:** "DYTC interface is not available". The firmware profile comes from `lenovo-wmi-gamezone` instead (`low-power balanced performance custom`), and power-profiles-daemon runs on top of it (`amd_pstate` and `platform_profile`), so Laptux uses power-profiles-daemon. `lenovo-wmi-other` loads but has no fan targets, so there are no fan curves.
- **Touchpad:** an I2C HID touchpad (`MSFT0002:00 04F3:31AD`), switched through GNOME, since the EC has no touchpad switch.
- **Graphics:** no MUX switch (the `devices.toml` note). `prime-select` offers `on-demand`, `nvidia` and `intel`, where `intel` means the integrated GPU, AMD here.
- **Battery names as bytes:** the firmware hands over the maker and model as hex text (`0x4C 0x32 0x30 …`, upower shows the same). Laptux decodes it to "SMP L20M3PC2".
- **Screen brightness after a reboot** (not Laptux): `amdgpu` and `nvidia` load at the same time, and the one that registers first takes the lower DRM card number, so the AMD backlight was `amdgpu_bl2` on one boot and `amdgpu_bl1` on the next. systemd-backlight saves the brightness under the name it had at shutdown, finds nothing under the new name at boot, and leaves the screen at 100 %. Loading `amdgpu` first keeps the name `amdgpu_bl1`: a file in `/etc/modprobe.d/` with `softdep nvidia pre: amdgpu` followed by nvidia's own soft dependencies (`modinfo -F softdep nvidia`), since only the first softdep line for a module applies. With it, the brightness came back after a reboot (9 December 2026).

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
| `fan.mode` | `ideapad_laptop: fan_mode` | `0`, Super silent (`0`, `1`, `2`, `4`) | Not tried in this run; hidden since the second run (the firmware ignores it). |

Also passed: the install (helper mode 755, `laptux-restore.service` enabled), CLI exit codes 3 and 4, the Performance page refresh, no CPU use from the tray, every page, a narrow window, keyboard-only use, screen reader names, the Battery page against `upower -d`, the status texts, the "No MUX switch" note in Diagnostics, Copy report, the firmware update check, the tray menu, start at login, Indonesian and Arabic (right to left), and the themes.

What failed, and what came of it:

- **Six `laptux set` checks timed out** (exit 124 after 300 s): every `laptux set` from a terminal opens its own password window (polkit keeps the authorisation per calling process; the app asks once), and the windows opened behind the terminal. Not a hardware problem. The kit now says when a password window opens and what to do after a timeout (PR #30).
- **Touchpad lock-out:** with no mouse at hand there was no way to click it back on. The app now asks "Keep this change?" and turns the touchpad back on after 15 seconds (PR #30), confirmed on this laptop.
- **Fn+Esc:** the switch was waiting for an unanswered password window; it worked when tried again.
- **System → Backends** is a read-only list by design; the kit's question now says so.
- **Kernel log:** a kernel warning at boot (about 6 s in, while `amdgpu`, `nvidia_modeset` and `kvm_amd` were loading) was kept only in part, its module list. The kit now keeps the headline of kernel warnings too.

Skipped: the NVIDIA "Sleeping"/"Active" line (no game run), "My device" without "Demo mode" (not watched), the keyboard backlight hotkey and Always-on USB (not on this laptop; the kit no longer asks about settings a laptop does not have).

### Second run (9 December 2026)

Same laptop, `.deb` built from `f089bbb` (PRs #30 and #31): 19 passed, 3 failed, 24 skipped.

- **Every CLI check passes now:** Conservation mode, Rapid Charge and Standard, `laptux rapid off` leaving Conservation mode on, Fn Lock on and off, the three power modes, exit codes 3 and 4. Each password window was answered.
- **Fan mode failed:** `laptux set fan.mode 1` and `4` exited 0 but read back `0`. Written straight to sysfs afterwards, `4` and then `1` read `0` every second for 8 seconds: the firmware ignores `fan_mode`. Laptux hides the setting on this model now (PR #32).
- **The app questions were skipped:** the kit only said to open Laptux, and the window was waited for; "My device" was marked failed for that reason. The kit now opens Laptux itself (PR #32).
- **Kernel log:** the warning at boot is now kept whole: `WARNING: arch/x86/kernel/cpu/bugs.c:3790 at __warn_thunk` from `modprobe` 6.2 s in, while `nvidia_modeset` (out of tree, tainted `O`), `amdgpu`, `kvm_amd` and `snd_rpl_pci_acp6x` were loading. It is the CPU mitigations' check for an unpatched return thunk, most likely tripped by the NVIDIA module, the one out-of-tree module loading then. It does not involve `ideapad_laptop` or Laptux.

### Third run and the restore checks (9 December 2026)

`.deb` built from `99bf3d0` (after PR #32): 40 passed, 0 failed, 2 skipped.

- **The app:** Laptux opened by itself for the questions, and each one passed. That covers "My device" without "Demo mode", every page, a narrow window, keyboard-only use, screen reader names, and the Battery page against `upower -d` with its status texts. It also covers one password prompt and Cancel in the app, "Conservation mode" with the battery resting, mic mute, the touchpad's "Keep this change?" countdown, Fn+Esc, Fn+Q, the Performance page refresh, no CPU use from the tray, Backends, Diagnostics, firmware updates, the tray menu, Indonesian and Arabic, and the themes. Fan mode is gone from the Devices page. Rapid Charge and Conservation mode are one setting (`charge_types`), so choosing one replaces the other; the CLI checks passed for each.
- **The NVIDIA line** was skipped in the run and checked by hand afterwards. It said "Active" while `nvidia-smi -l 1` ran. It said "Sleeping" again about 9 seconds after that stopped, when `power/runtime_status` went back to `suspended`.
  - **Colours:** at the maintainer's request (PR #33), grey while sleeping, yellow when active on battery, and green with the charger in. Checked on the laptop.
  - **`nvidia-smi` error:** `nvidia-smi -l 1` stopped with "Unexpected NVML event" when the charger was pulled or plugged in. That is how nvidia-smi handles a change of power source, not Laptux.
- **Suspend** (`--suspend`, `.deb` from `0e6e2df`): the laptop went into `deep` sleep and woke, and Conservation mode was still on.
- **Reboot:** with Start at login on, Laptux started in the tray without a window. `--after-reboot` found Conservation mode restored.
- **Skipped:** the NVIDIA question (see above), and Start at login (checked at the reboot).
- **Uninstall** (`sudo apt purge laptux`): `/usr/lib/laptux`, `/usr/libexec/laptux`, `/var/lib/laptux`, the polkit action, `laptux-restore.service`, the system-sleep hook and the menu entry were gone, and `laptux` was no longer found.
  - **Left behind:** the tray icon, until the running copy was quit. The per-user files stayed too: `~/.config/laptux/` and the Start at login entry in `~/.config/autostart/`. systemd's autostart generator skips that entry once its program is gone, and new entries also carry `TryExec` for other session managers (PR #35).
  - **Reinstall:** `sudo apt install` with the path to the `.deb` worked: the service was enabled again and Conservation mode was still set. Plain `apt install laptux` finds nothing, since Laptux is in no apt repository.

### Conservation mode stop level (9 December 2026)

The battery was at 50 % (Conservation mode on). It was logged every 30 seconds after the charger went in:

- **Charging:** about 26–27 W from 13:15, one percent every 30–40 seconds.
- **Stop:** at 13:22, at 60 % (23.8 of 39.9 Wh), the status turned to "Not charging" with the charger still in. The charge power fell to 0 W and stayed there.
- **Result:** this is the low end of the 60–80 % the checklist expects. The model is marked `verified` with this check.

### Restore at boot never ran (9 December 2026)

The first real shut down with Charge to full while off on (PK-X13, Conservation mode on, battery at 60 %, charger in) left the battery at 60 % after an hour. The journal of that boot and the next one showed why:

```
power-profiles-daemon.service: Found ordering cycle: laptux-shutdown.service/stop after multi-user.target/stop after power-profiles-daemon.service/stop - after laptux-shutdown.service
power-profiles-daemon.service: Job laptux-shutdown.service/stop deleted to break ordering cycle starting with power-profiles-daemon.service/stop
multi-user.target: Found ordering cycle: laptux-restore.service/start after power-profiles-daemon.service/start after multi-user.target/start - after laptux-restore.service
multi-user.target: Job laptux-restore.service/start deleted to break ordering cycle starting with multi-user.target/start
```

- **Cause:** both units were ordered after power-profiles-daemon, which this system orders after `multi-user.target`, the target that starts both units. To break the cycle systemd dropped the Laptux unit, at every boot and at the power off.
- **Effect:** `laptux-restore.service` never ran at boot on this laptop. Conservation mode came back after the reboot checks above only because the firmware keeps it; a setting the firmware forgets would have stayed lost. The shut down never lifted Conservation mode.
- **Fix:** the units are ordered only after units that start before `multi-user.target` (`tests/test_units.py`). The kit's after-reboot run now checks that `laptux-restore.service` really ran at that boot.
- **Checked again** after the fix (PR #38): see the next section.

### Charge to full while off (9 December 2026)

PK-X13 with the fix of PR #38 installed. Conservation mode was on, Charge to full while off was on, and the battery was at 60 % with the charger in.

- **Shut downs:** at 16:25 and at 16:33 (after a one-minute start in between), the journal shows `laptux-helper: lifted battery.charge_mode (conservation) to charge to full while off`, written by the stop command of `laptux-shutdown.service`.
- **While off:** the battery charged from 60 % to 94 %.
- **Starts:** at 16:32 and at 17:06, `laptux-restore.service` ran and logged `restored battery.charge_mode = conservation`.
  - `charge_types` read `Fast Standard [Long_Life]` again, and the status was "Not charging" at 94 %.
  - `lifted` in `state.json` was empty again.
- **Journal:** the boots after the fix have no ordering cycle with Laptux.

### Next runs

To check this model again, for example after a kernel or BIOS update, run the kit with `python3 tools/hardware_test.py --lang id`. Without the kit, follow [docs/testing/manual-checklist.md](../testing/manual-checklist.md), sections 1–4 and 6, and record the results here.
