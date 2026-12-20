# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- **A secret scan for contributors:** CI scans every push and pull request with gitleaks, and an optional hook does the same before each commit (`lefthook install`, see CONTRIBUTING.md).

### Changed

- **The hardware test kit tries the charge limit on every brand** that has one, not only on MSI: 60, 80 and 100, read back through Laptux and sysfs. Where there is also a start threshold (ThinkPad, Huawei, Framework), both move together with `laptux threshold`, 10 apart, and go back the same way, since the kernel refuses a stop at or below the start.
- **The Arch PKGBUILD builds the release's source tarball**, so it can go to the AUR as it is: `source` and `sha256sums` point at the GitHub release, `build()` and `package()` work in the unpacked tarball, and `.SRCINFO` comes with it. `packaging/arch/build-arch.sh` still builds the checkout. The install script says which services it enabled.

## [0.2.0] - 2026-12-09

Hardware status: only the Lenovo IdeaPad Gaming 3 15ACH6 is verified on real hardware. Every other model, the MSI laptops included, is supported through tests on recorded or simulated sysfs trees and waits for a hardware report ([send one](https://github.com/aangandhika/laptux/issues/new?template=hardware_report.yml)).

### Changed

- **Laptux is a laptop control center for Linux.** Lenovo and MSI are supported today, and the code is being prepared for more brands.
- **New architecture:** a hardware-independent core, generic backends for standard kernel interfaces, and vendor plugins (Lenovo first). For each setting the matching vendor plugin is tried first, then the standard interface.
- **Setting IDs are vendor-neutral:** `keyboard.fn_lock`, `keyboard.backlight`, `usb.always_on`, `camera.power`, `fan.mode`.
- **Charge thresholds:** the start and stop thresholds are separate settings (`battery.charge_start_threshold`, `battery.charge_end_threshold`). `laptux threshold 75-80` still sets both, in an order the kernel accepts.
- **Helper:** it writes only what the write manifests allow, only inside `/sys`, and ignores the environment. One password prompt covers several settings.
- **Diagnostics:** `laptux doctor --report` is now `laptux report`.
- **Lenovo is a plugin.** Lenovo naming, kernel modules and diagnostics moved out of the core into `laptux/vendors/lenovo/`. Lenovo's own names ("Conservation mode", "Rapid Charge", the Fn+Q and Fn+Space hints) now only appear on Lenovo laptops; other brands see "Long life" and "Fast charging".
- The About dialog, the Settings page and the README carry a disclaimer: Laptux is not affiliated with any laptop manufacturer.
- Python 3.11 or newer is required (was 3.9). CI tests Python 3.11 to 3.15 and runs mypy, and builds, installs and removes the `.deb` in an Ubuntu 26.04 container.
- Translations: Indonesian must be complete for a change to be merged. Other languages may lag behind and fall back to English until a release (`make check-release`).
- **GPU state colours** on the dashboard and the Performance page: "Sleeping" is grey; an active NVIDIA (discrete) GPU is yellow on battery, where it costs battery life, and green with the charger in. It was green while sleeping and yellow whenever active, which looked like a warning during a game on the charger.

### Fixed

- `laptux-restore.service` did not run at boot, and `laptux-shutdown.service` did not run at a power off, where power-profiles-daemon (or TLP) is ordered after `multi-user.target`, as on the IdeaPad Gaming 3 with AnduinOS: their `After=` on those services made an ordering cycle, which systemd broke by dropping the Laptux unit. They are now ordered only after units that start earlier.
- The root directory of the `.deb` package had mode 0700.
- Choosing the `custom` power mode on a Legion always failed, because the kernel only reports that mode. It is now shown as "Current mode: Custom" and no longer offered.
- A setting whose driver disappeared now fails with a clear error instead of a Python `TypeError`.
- The Battery page no longer says "start charging below the first value" on laptops that only have a stop threshold.
- Two sensors with the same label (two SSDs, two fans) showed as one row on the Performance page. Such labels are now numbered.
- The Charge thresholds group showed no Experimental badge for an experimental backend, and let the stop threshold go below what the backend accepts.
- Results of background work (the Diagnostics checks on the System page) could appear seconds late while the window was busy drawing.
- Right after a change, a setting could briefly show its old value again when a background refresh overlapped the write.
- Turning the touchpad off in the app could leave a laptop without a mouse with no way to click it back on (found on an IdeaPad Gaming 3). The app now asks "Keep this change?" and turns the touchpad back on after 15 seconds unless "Keep Change" is chosen; Enter and Escape also undo it.
- Hardware test kit: an arrow key typed into an answer put `^[[D` in the report. Answers can now be edited with the arrow keys, and escape sequences are removed. The kit also says each time a password window opens, since every `laptux set` asks again and the window can hide behind the terminal, and what to do when no password came within 5 minutes.
- The Battery page showed the maker and model of some batteries as hex bytes (`0x53 0x4D 0x50 0x00 …` on an IdeaPad Gaming 3, whose firmware hands them over like that). They are now decoded ("SMP L20M3PC2").
- Hardware test kit: a kernel warning kept only its module list in `kernel-log.txt`; its headline and trace markers are kept now. The kit no longer asks about a keyboard backlight or Always-on USB on a laptop without them, and tries the Lenovo fan modes (all but Dust cleaning).
- IdeaPad Gaming 3 15ACH6: Fan mode is no longer shown. The firmware ignores `fan_mode` (a written value reads back as Super silent), and the fans follow the power mode (Fn+Q).
- Hardware test kit: it opens the Laptux window for the questions about the app. A run skipped all of them, waiting for the window to open by itself.
- Start at login: the autostart entry now names its program in `TryExec`, so session managers skip it once Laptux is uninstalled. A package cannot remove the entry from the user's config.

### Added

- **Every language is complete:** all 590 strings are translated into the 17 languages (Arabic, Bengali, Chinese, English, French, German, Hindi, Indonesian, Japanese, Korean, Portuguese, Russian, Spanish, Thai, Turkish, Urdu and Vietnamese). The translations other than Indonesian have not yet been checked by native speakers; corrections are welcome.
- **RPM and Arch Linux packages** (`packaging/rpm/build-rpm.sh`, `packaging/arch/build-arch.sh`): CI builds, installs and removes them in Fedora 45 and Arch Linux containers, as it does the `.deb` on Ubuntu 26.04. A release runs every CI check first and attaches all three packages with the source tarball and checksums.
- **Charge to full while off** (Battery page, off by default; a warning explains it before it turns on): Conservation mode or another charging limit stays on while the laptop runs, and the battery charges to 100 % while it is shut down. At a power off (not a reboot) the helper lifts the charging mode and saves it; the next start puts it back, even with restoring turned off. New unit `laptux-shutdown.service`, active from boot without a process. Roadmap package PK-X13.
- **First verified model:** the IdeaPad Gaming 3 15ACH6, after three runs of the hardware test kit, the suspend, reboot and uninstall checks, and Conservation mode stopping at 60 % (`docs/hardware/lenovo.md`).
- **First real fixture:** `ideapad-gaming-3-real`, recorded with `laptux report --capture` on an IdeaPad Gaming 3 15ACH6 (AnduinOS 2.0.6, Linux 7.0), also a demo profile. The tests check that it offers exactly the settings Laptux offers on that laptop. The report is in `docs/hardware/lenovo.md`.
- **Hardware test kit** (`tools/hardware_test.py`, standard library only, also from a USB stick): collects what a hardware report needs (device, BIOS and EC versions, drivers, kernel log lines, sysfs, `laptux report` and the capture), tries every setting through the CLI and reads it back from sysfs, asks about what only a person can see (in English or Indonesian), puts every setting back, and checks restore after a reboot or a suspend. Results in one folder and a `.tar.gz`, without serial numbers, UUIDs or MAC addresses.
- **Fan curves on ASUS ROG and TUF laptops** (`fan.cpu_curve`, `fan.gpu_curve`, `fan.mid_curve`): the fan speed at each temperature, run by the firmware, so nothing has to keep running. Through asusd when it runs (the curves of the current power mode), else written by the helper into `asus-wmi`'s `asus_custom_fan_curve`, restored at boot and after resume, and written again after Laptux changes the power mode. Laptux refuses curves that go down or leave the fans too slow when the laptop is hot (at least 20 % from 80 °C, 40 % from 90 °C). `laptux set fan.cpu_curve 30:0,40:10,…` or `firmware`; the Devices page shows which curve runs. New demo profile `tuf-gaming-a15`. Roadmap package PK-X04; editing curves in the app is PK-X05.
- **HP and Dell business models** (EliteBook, ProBook, ZBook; Latitude, Precision, OptiPlex): their BIOS settings from `hp-bioscfg` and `dell-wmi-sysman` in the read-only viewer, sorted into groups (battery and power, security, boot, ...), with the default value where the current one is hidden or differs, and words for Dell's abbreviated values. HP's ranges (`lower_bound`/`upper_bound`), Sure Start, Secure Platform Management keys and identifier settings are handled; Dell's values need root (`sudo laptux bios`). Dell Latitude charging through `dell-laptop` is generic. Roadmap package PK-V06.
- **BIOS settings, read-only:** `laptux bios` (with `--json` and a search word) and a "BIOS settings" page show every setting the firmware exposes through `/sys/class/firmware-attributes` (think-lmi, dell-wmi-sysman, hp-bioscfg, samsung-galaxybook, asus-armoury, lenovo-wmi-other, coreboot): type, value, accepted values and pending restarts. Passwords, serial numbers, asset tags and UUIDs never show, and `authentication/` is never read. `laptux report --capture` includes the settings under the same rules. Roadmap package PK-X01.
- **Gigabyte plugin** for AERO, AORUS and Gigabyte Gaming laptops (docs in `docs/vendors/gigabyte.md`). The official kernel has no driver for them; with the out-of-tree gigabyte-laptop-wmi module, Laptux offers its charge limit (60–100%) and fan mode (normal, silent, gaming) as experimental settings, at either of the module's node paths, and shows its sensors labelled CPU, GPU and mainboard. A note with a link points to the module on laptops without it. Roadmap package PK-V10.
- Conflicts: GigaCenter, whose daemon writes the embedded controller of Gigabyte laptops directly.
- **ASUS plugin** for ROG, TUF, Zenbook and Vivobook laptops (docs in `docs/vendors/asus.md`). When asusd and supergfxd run, Laptux changes the charge limit and the power mode through asusd and the GPU mode through supergfxd, over D-Bus and without a password; it never writes the files they own, also when it cannot reach them, and says why. Without them, `asus-wmi` works through the generic backends. Everything else stays with asusctl. Roadmap package PK-V05.
- Conflicts: asusd and supergfxd are no longer reported for settings Laptux changes through them.
- **Acer plugin** for Predator and Nitro laptops (`acer-wmi`, docs in `docs/vendors/acer.md`): power modes through the standard interfaces with PredatorSense's names (Eco, Quiet, Balanced, Performance, Turbo), temperatures and fans labelled CPU and GPU, a **Maximum fan speed** switch on the Turbo fan mode of `pwm1_enable`/`pwm2_enable` (Linux 6.19+), and the 80% battery health mode of `acer-wmi-battery` (Linux 7.4) as "Limit to 80%". With the out-of-tree Linuwu-Sense module, its battery limiter and fan speed are offered as experimental settings. Roadmap package PK-V04.
- Conflicts: Div Acer Manager Max, whose daemon sets the same Acer settings through Linuwu-Sense.
- **Dell plugin** for Alienware and Dell G laptops (`alienware-wmi`, docs in `docs/vendors/dell.md`): power modes through the standard interfaces, with the performance mode named **G-Mode** on the models where the driver turns G-Mode on, temperatures and fans (shown as "Dell"), and a **CPU and GPU fan boost** in percent (`fan.cpu_boost`, `fan.gpu_boost`) on the Devices page, applied with one password prompt. The charging modes and thresholds of `dell-laptop` work through the generic backends. Roadmap package PK-V03.
- When a driver offers both a low-power and a quiet mode, they are called "Low power" and "Quiet" instead of "Quiet" twice.
- `devices.toml` match fields take a list of patterns, and model labels in it are translated like notes.
- **HP plugin** for OMEN and Victus laptops (`hp-wmi`, docs in `docs/vendors/hp.md`): power modes per board and fan speeds through the standard interfaces (fans shown as "HP"), the board ID as machine type, and an experimental **Maximum fan speed** switch on `pwm1_enable`. Roadmap package PK-V02.
- **Conflicts with other tools** on the dashboard, in `laptux status` (also `--json`) and in Diagnostics: besides TLP charge thresholds, GNOME extensions and TLP with power-profiles-daemon, Laptux now recognises TLP setting the power mode without tlp-pd, auto-cpufreq (with power-profiles-daemon, `platform_profile` or charge thresholds), TuneD without tuned-ppd, power-profiles-daemon and tuned-ppd both enabled, system76-power, asusd and supergfxd, and says what to do about each. Roadmap package PK-X02.
- **Framework plugin** (docs in `docs/vendors/framework.md`): the thresholds and charge behaviour of `cros_charge-control` (Linux 6.11+), the keyboard backlight and the EC's temperatures and fans through the standard interfaces, the EC firmware version, and a clear note when the EC keeps Framework's own charge limit (set it in the BIOS setup or with `framework_tool`). Roadmap package PK-V08.
- Sensors of ChromeOS embedded controllers are named "EC".
- **Huawei and HONOR plugin** for MateBook and MagicBook laptops (`huawei-wmi`, Linux 5.5+, docs in `docs/vendors/huawei.md`): start/stop charge thresholds through the standard interface and Fn Lock, with a hint when newer models need Linux 7.3 for Fn Lock. Roadmap package PK-V07.
- **Samsung plugin** for Galaxy Books (`samsung-galaxybook`, Linux 6.15+, docs in `docs/vendors/samsung.md`): Samsung's names for the power modes (Silent, Quiet, Optimized, High performance), the stop threshold with Samsung's hint, the keyboard backlight, and the firmware settings Always-on USB, "Power on when opened" and "Block camera and microphone" (new IDs `power.on_lid_open` and `privacy.block_recording`). Roadmap package PK-V01.
- **MSI plugin** (`laptux/vendors/msi/`, docs in `docs/vendors/msi.md`) for the msi-ec driver. The charge limit works with msi-ec of the official kernel (Linux 6.4+) or the DKMS driver; MSI laptops show only "Stop charging at", because their firmware always starts charging 10% below it. With the msi-ec DKMS driver: shift modes (Eco, Comfort, Sport, Turbo), fan modes (with a warning for Silent, which stops the fans), Cooler Boost, webcam and the Fn/Windows key position, as experimental features. Diagnostics show the EC firmware version, explain a missing or limited driver with a link to the docs, and warn when MControlCenter is installed.
- **Experimental features switch** in Settings → Advanced, with a warning first. Settings of out-of-tree drivers stay hidden until it is on, carry an "Experimental" badge and are never re-applied at boot. The CLI follows the same choice; `laptux --experimental` turns them on for one command.
- **Roadmap:** `docs/roadmap/` with twelve work packages for more brands (Samsung, HP, Dell, Acer, ASUS, Huawei, Framework, Gigabyte) and cross-cutting features (BIOS settings viewer, conflict detection, software fan curves), each with its kernel sources and steps. `tools/packages.py` lists them.
- **For contributors:** a working vendor plugin template (`laptux/vendors/_template/`), a vendor page template, an "Adding a vendor" guide in CONTRIBUTING.md, and a "Device support request" issue form.
- **Manual test checklist** (`docs/testing/manual-checklist.md`) for the release, and `docs/hardware/` for real-hardware reports.
- The README's support table shows the support level of every brand (verified, unverified or experimental).
- **Notices on the dashboard:** problems the vendor plugin finds, such as a missing driver, with a "Learn more" link.
- **Temperatures and fan speeds** from the hardware monitors (hwmon): on the Performance page (refreshed every 2 seconds while the window is open) and in `laptux status`.
- **`laptux report`** with `--json`: the device without serial numbers, the drivers, which backend serves each setting and why the others do not, sensors and checks.
- **`laptux report --capture DIR`**: an archive of the relevant sysfs files, without serial numbers, UUIDs or MAC addresses, ready to become a test fixture for your model.
- **Backends on the System page:** which backend serves each setting, and the status of the others.
- **Laptops without a vendor plugin:** standard interfaces (power mode, stop threshold, keyboard backlight, sensors) work on laptops of any brand.
- Recorded test fixtures replace the built-in simulated laptops, with a new generic laptop.
- **Per-model data** in `laptux/vendors/<id>/devices.toml`, without Python code: notes shown in diagnostics and reports, features to hide and wording for one model. The first note explains that the IdeaPad Gaming 3 15ACH6 has no MUX switch.
- **Docs:** `docs/vendors/lenovo.md` and `docs/vendors/generic.md` replace `docs/HARDWARE.md`.
- `laptux --help` is now a full command reference: every command, every setting with its values, other settings, examples and a note on model-specific values. `laptux COMMAND --help` explains one command. Both are translated.
- README and README.id.md: tables of every CLI command and setting, with values, setting IDs, notes and exit codes.

### Changed

- `laptux conservation off` and `laptux rapid off` only leave their own mode. Before, `rapid off` while Conservation mode was on switched the laptop to Standard charging.
- `laptux rapid on` on a laptop without Rapid Charge says it is not supported (exit code 4) instead of listing the accepted values.
- `conservation` and `rapid` also accept `1`/`0`, `true`/`false`, `yes`/`no` and `enable`/`disable`.
- README: animated tour, light/dark comparison, a screenshot of every page, Legion/ThinkPad/older IdeaPad examples, theme and language galleries and a command-line example.
- AppStream metadata lists the Performance and Devices pages as extra screenshots.

### Fixed

- `install.sh`: icon and desktop caches are refreshed with explicit `if` blocks (ShellCheck SC2015).

## [0.1.0] - 2026-11-30

First public version.

### Added

- **Battery**
  - Conservation mode and Rapid Charge through `charge_types` (Linux 6.17+ / 6.19+), with a fallback to the legacy `conservation_mode` attribute.
  - Start/stop charge thresholds and charge behaviour for ThinkPad and other laptops.
  - Battery health, capacity, cycle count, power draw and time estimates.
- **Performance**
  - Power mode through power-profiles-daemon or tuned-ppd (no root needed), or through `platform_profile`.
  - GPU list with runtime sleep state, NVIDIA telemetry only while the GPU is awake, and GPU mode through `prime-select` or `envycontrol`.
- **Devices**: Fn Lock, Always-on USB, camera power, fan mode, keyboard backlight (UPower or LED class), touchpad (EC or GNOME) and microphone mute.
- **System**: device and system information, firmware update check through fwupd, and diagnostics that detect conflicts with TLP, UPower and GNOME extensions. The report can be copied for bug reports.
- **Desktop app**: GTK 4 and libadwaita interface with 6 pages, 9 themes, light/dark mode and a responsive layout.
- **Tray icon** (StatusNotifierItem + DBusMenu). Closing the window keeps the app running; the tray menu has quick toggles and Quit. Optional start at login.
- **Languages**: 17, with English as the default. Switching is live, and Arabic and Urdu are laid out right-to-left.
- **`laptux`** command-line tool with shortcuts and JSON output.
- **Privileged helper** started through pkexec, with strict validation, an optional password-less polkit rule, and restore at boot and after resume.
- **Demo mode** with five simulated laptops, unit tests and a headless GUI and tray smoke test.
- **Packaging**: cross-distribution `install.sh`, Makefile, `.deb` build script, Arch PKGBUILD and RPM spec.

[Unreleased]: https://github.com/aangandhika/laptux/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/aangandhika/laptux/releases/tag/v0.2.0
[0.1.0]: https://github.com/aangandhika/laptux/releases/tag/v0.1.0
