# Manual test checklist (release gate)

Unit tests run on recorded laptops. Before a release, the maintainer runs this checklist on real hardware: the **Lenovo IdeaPad Gaming 3 15ACH6** and the **MSI Katana GF66 12UE**, both on **AnduinOS 2.0** (Ubuntu 26.04 base, Linux 7.0, GNOME 50). SPEC.md §21 lists it as the release gate, not a merge gate.

How to use it:

- **The test kit does most of it:** `python3 tools/hardware_test.py` (also runs alone from a USB stick, next to the `.deb`). It collects what a report needs, tries every setting of sections 4 and 5 through the CLI and reads the result back from sysfs, then asks about what only a person can see, and puts every setting back. Run it again with `--after-reboot` after a reboot and with `--suspend` for the resume check. `--lang id` asks in Indonesian. Everything ends up in one folder and a `.tar.gz`, without serial numbers, UUIDs or MAC addresses. It also runs in a live session (AnduinOS from a USB stick, without installing), except the reboot and start-at-login checks.
- Copy the list into an issue or a scratch file per laptop and tick as you go.
- Write the results, the kernel version and the BIOS version in `docs/hardware/lenovo.md` and `docs/hardware/msi.md`. **Never** write serial numbers, UUIDs or MAC addresses.
- A model becomes `verified` only when its own section passes (SPEC.md §9).
- Anything that fails becomes an issue, with the output of `laptux report`.

## 1. Before you start

- [ ] `uname -r`, `cat /etc/os-release`, BIOS version (`cat /sys/class/dmi/id/bios_version`) noted.
- [ ] No other battery or power tool active: TLP, auto-cpufreq, GNOME battery extensions, MControlCenter (or note them; Laptux should warn).
- [ ] power-profiles-daemon is running (`systemctl status power-profiles-daemon`).

## 2. Install

- [ ] Build or download the package: `make deb` (or the release asset), then `sudo apt install ./dist/laptux_*_all.deb`.
- [ ] `laptux --version` prints the release version; `laptux --help` works in a terminal without a display (`ssh` or a TTY).
- [ ] `stat -c %a /usr/libexec/laptux/laptux-helper` prints `755`.
- [ ] `systemctl status laptux-restore.service` shows the unit (enabled).
- [ ] `systemctl is-active laptux-shutdown.service` prints `active`.
- [ ] Laptux appears in the app grid with its icon.

## 3. Both laptops

**App basics**

- [ ] The window opens on "My device" with the right model name, BIOS version and OS.
- [ ] No "Demo mode" banner.
- [ ] Every page opens: My device, Battery, Performance, Devices, System, Settings.
- [ ] The window works at 360 px wide (sidebar collapses) and by keyboard only (Tab, arrows, Enter, Escape).
- [ ] Screen reader (Orca, Super+Alt+S): switches and rows are read with their names.

**Battery**

- [ ] Charge, health, cycles and power look plausible next to `upower -d`.
- [ ] Status text matches reality: plugged in and charging, plugged in at the limit, on battery.
- [ ] The charge limit setting of this laptop (sections 4 and 5) changes the sysfs value, and charging really stops there.
- [ ] One password prompt per change (polkit). Cancelling the prompt shows "Authorization was cancelled." and the old value comes back.

**Power and performance**

- [ ] Each power mode can be chosen in the app and in `laptux profile <mode>`.
- [ ] Changing the mode with the hotkey or GNOME's quick settings shows up in Laptux within a few seconds.
- [ ] Temperatures and fan speeds refresh every 2 seconds on the Performance page, and stop while the window is hidden in the tray (`top`: no Laptux CPU use).
- [ ] The NVIDIA GPU shows "Sleeping" in grey when idle, and "Active" while an app uses it (`nvidia-smi -l 1` keeps it awake): yellow on battery, green with the charger in.
- [ ] GPU mode (if `prime-select` or `envycontrol` is installed): switching asks to restart, and the mode is active after the restart.

**Keyboard and devices**

- [ ] Keyboard backlight levels change from the app and from the keyboard hotkey, and the app follows the hotkey.
- [ ] The microphone mute switch mutes and unmutes the microphone.
- [ ] Touchpad Off (keep a mouse at hand, or use only the keyboard): "Keep this change?" appears; Enter, Escape or no answer for 15 seconds turns the touchpad back on, and only "Keep Change" keeps it off.

**System and diagnostics**

- [ ] System → Backends lists the driver or service in use for each setting (a read-only list).
- [ ] System → Diagnostics shows no unexpected warning. "Copy report" puts the report on the clipboard.
- [ ] Firmware updates: "Check now" answers (updates or "No firmware updates available").
- [ ] `laptux doctor` and `laptux report` match the Diagnostics page.
- [ ] `laptux report --capture ~/` creates an archive; `tar -tzvf` lists no `product_serial`, `board_serial`, `product_uuid` or MAC address. Unpacked into `tests/fixtures/sysfs/<vendor>/<model>/`, it becomes the real fixture of this laptop (`synthetic = false`).

**Restore**

- [ ] Change the charge setting, reboot: it is back (`journalctl -u laptux-restore` shows what was restored).
- [ ] Suspend and resume: the charge setting is still there.
- [ ] Battery → Startup → turning restore off stops it at the next boot.
- [ ] Where the charging mode can be lifted: Battery → Charge to full while off on, Conservation mode (or another limit) on, battery below the limit, charger in. Shut down for a while, then start: the battery is above the limit, and the mode is on again (`journalctl -b -1 -u laptux-shutdown` and `journalctl -b -u laptux-restore`). A reboot instead of a shut down keeps the mode.

**Tray, languages and themes**

- [ ] Closing the window keeps the tray icon (AppIndicator extension on). The tray menu shows the battery line, the power modes and the charging shortcuts, and they work.
- [ ] "Start at login" starts Laptux hidden in the tray after logging in again.
- [ ] Settings → Language → Bahasa Indonesia: every page is in Indonesian. Arabic: the layout is mirrored.
- [ ] A few themes and light/dark mode look right on every page.

**CLI**

- [ ] `laptux status`, `laptux list`, `laptux get ID`, `laptux set ID VALUE` and the shortcuts in `laptux --help` work; a wrong value exits with code 3, an unsupported setting with 4.

## 4. Lenovo IdeaPad Gaming 3 15ACH6

- [ ] "Conservation mode" (not "Long life") on the Battery page and the dashboard; with it on, charging stops at about 60–80% and the status says the battery is resting.
- [ ] Rapid Charge (Linux 6.19+, if the firmware reports it): turning it on turns Conservation mode off; `laptux rapid off` while Conservation mode is on changes nothing.
- [ ] Fn Lock follows Fn+Esc within 3 seconds, and the app's switch changes the key row. A switch waits while its password window is open, so answer that first.
- [ ] Always-on USB (if the app shows it) charges a phone while the laptop sleeps or is off. The 15ACH6 has none under Linux 7.0, nor a keyboard backlight setting.
- [ ] Fan mode (if the app shows it): Super silent is quieter than Efficient thermal dissipation. The 15ACH6 shows none: its firmware ignores `fan_mode`.
- [ ] Power modes follow Fn+Q.
- [ ] Camera switch (if the model has the EC camera switch) turns the webcam off for every app.
- [ ] Diagnostics shows the note "No MUX switch …" for this model.

## 5. MSI Katana GF66 12UE

**Without the msi-ec DKMS driver**

- [ ] `sudo dmesg | grep -i msi` shows whether the official kernel's msi-ec loaded, and which EC firmware it reports. Note it in `docs/hardware/msi.md`.
- [ ] If it did not load: the dashboard shows "The msi-ec driver is not loaded" with a "Learn more" link to `docs/vendors/msi.md`.

**With the msi-ec DKMS driver** (installed as `docs/vendors/msi.md` describes)

- [ ] `cat /sys/devices/platform/msi-ec/fw_version` matches "EC firmware …" in Diagnostics.
- [ ] Battery page: only "Stop charging at", with the MSI note. 60, 80 and 100 work; `charge_control_start_threshold` follows at stop − 10; charging stops at the limit.
- [ ] Keyboard backlight levels 0–3 work.
- [ ] Dashboard: "More MSI settings are available" while Experimental features is off; the Devices page shows none of them.
- [ ] Settings → Advanced → Experimental features: the warning appears; Cancel keeps it off; Turn On rebuilds the window, and each experimental setting carries the "Experimental" badge.
- [ ] Power mode: Eco, Comfort and Turbo each change `shift_mode`, and the laptop's behaviour (fan noise, clocks) changes accordingly.
- [ ] Fan mode: Auto and Advanced work; Silent stops the fans and shows the warning; switch back to Auto right after.
- [ ] Cooler Boost on and off (the fans spin up and down).
- [ ] Camera off and on (check with GNOME Camera).
- [ ] Fn and Windows keys: left and right swap the keys.
- [ ] `laptux --experimental status` and `laptux set fan.boost on` (without `--experimental`: the hint) behave as documented.
- [ ] Reboot: the charge limit is restored; note which experimental settings the EC kept by itself (Laptux does not restore them).
- [ ] If MControlCenter is installed: Diagnostics warns about it.

## 6. Uninstall

- [ ] `sudo apt purge laptux` removes `/usr/lib/laptux`, `/usr/libexec/laptux`, `/var/lib/laptux`, the polkit action and the systemd unit; `laptux` is no longer found.
- [ ] The per-user files stay (`~/.config/laptux/`, and with Start at login on, its entry in `~/.config/autostart/`, whose `TryExec` makes the session skip it), and nothing tries to start Laptux at the next login.
- [ ] Reinstalling works.

## 7. After the run

- [ ] Results written to `docs/hardware/lenovo.md` and `docs/hardware/msi.md`; models marked `verified` only where their section passed.
- [ ] The captures added as fixtures (`synthetic = false`), with tests passing.
- [ ] README support table updated.
- [ ] Issues opened for every failure.
