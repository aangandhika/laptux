# Handoff

Notes for the next agent session. Newest entry first. The order of authority is SPEC.md, then the active package file, then `docs/AUDIT.md`, then this file.

## 2026-12-20: a secret scan on every push and before each commit

Branch `ci/secret-scan`. The maintainer's cross-device standard (5 December 2026) has "`lefthook` + `gitleaks` in every repo", and on 20 December 2026 the maintainer asked for it here ("gas pasang di laptux sama tamu-rspon"). The same setup as rspon-chat and KantinKita.
- **CI job "Secret scan"**: gitleaks 8.30.1, image pinned by digest, over every commit (`fetch-depth: 0`), default rules, `--redact`. The release workflow runs it too, as it calls `ci.yml`.
- **Optional hook for contributors**: `lefthook.yml` runs `tools/scan-staged-secrets.sh` before each commit (staged changes only, under a second). It refuses a secret, printed `REDACTED`, and refuses every commit when gitleaks is missing. CONTRIBUTING.md, "Secret scan before each commit", has the install steps; CLAUDE.md and SPEC.md §19 say a finding is never skipped.
- **Checked**: the whole history, 230 commits on all branches, had no finding before the change. On the maintainer's MSI (Windows, Git for Windows) `lefthook install` ran in this clone; a staged made-up GitHub token was refused and its value not printed. `make lint` passes with the new script in ShellCheck.
- **Next:** `lefthook install` in the clones on the Lenovo (AnduinOS) and PC-HOME, after installing both tools there.

## 2026-12-18: AUR registration closed; Arch users install from the release

The maintainer tried to register an AUR account on 18 December 2026: "New account registration is temporarily closed" (HTTP 503, a wave of automated account creation; no date given, do not script retries). The maintainer chose to wait rather than let someone with an existing account publish the package. Until the AUR reopens, the README (both languages) tells Arch users to install the release's `.pkg.tar.zst` with `sudo pacman -U`, or to run `makepkg -si` in `packaging/arch`, and that there are no automatic updates without the AUR.
- **Next:** once registration reopens, the maintainer registers, then the first push (docs/RELEASING.md, "AUR"). Then replace the "Not in the AUR yet" note with `yay -S laptux` (or any AUR helper) in both READMEs.

## 2026-12-18: the test kit tries the charge limit on every brand

Branch `feat/kit-charge-limit-any-brand`, closing the kit gap noted for the ASUS report below. `tools/hardware_test.py` checked the charge limit from the command line only on MSI; the ASUS Vivobook would have had only the app question.
- `charge_limit_checks()` runs for every brand with `battery.charge_end_threshold`: 60, 80 and 100, read back through `laptux get` and the sysfs file. MSI calls it from `msi_checks()` with its own extra check (msi-ec moves the start threshold to stop − 10).
- **With a start threshold** (ThinkPad, Huawei, Framework) the kit runs `laptux threshold 50-60`, `70-80`, `90-100` and puts both back with one `laptux threshold`: the kernel refuses a stop at or below the start, so one threshold written alone could fail or leave the pair half restored. The simulated trees do not enforce that, so the ThinkPad test checks that no threshold is ever written alone.
- Tests: `AsusVivobook` and `ThinkPad` in `tests/test_hardware_test.py` (both failed before the change); every other kit test passes unchanged.

## 2026-12-18: the Arch PKGBUILD is ready for the AUR

Branch `packaging/aur-pkgbuild`. The ASUS user (an Arch user) suggested the AUR, and the maintainer asked to prepare the PKGBUILD ("siapin PKGBUILD buat AUR"). Publishing is not done: it needs the maintainer's AUR account (docs/RELEASING.md, "AUR").
- **One PKGBUILD for CI and the AUR.** `source` and `sha256sums` point at the release tarball (`laptux-0.2.0.tar.gz`, sum from the release's `SHA256SUMS`). `build()` runs `make` and `package()` runs `make install`, both in the unpacked tarball. `.SRCINFO` is committed.
- **CI still builds every change:** `build-arch.sh` packs the checkout with `git archive` under the release's file name, so makepkg uses it instead of downloading, and puts its checksum in a copy of the PKGBUILD.
- **New CI checks in the Arch job:** `.SRCINFO` equals `makepkg --printsrcinfo`. Once `pkgver` is released, the PKGBUILD is built from the downloaded tarball, as an AUR user would, and `namcap` runs. After each release, `main` fails until `sha256sums` follows the new tarball (RELEASING.md step 7).
- **namcap** (3.6.0) on the v0.2.0 build: `glib2` and `hicolor-icon-theme` were used but only pulled in through other packages, so they are in `depends` now (ArchWiki: list every direct dependency). Still warned: `/usr/libexec` is a non-standard directory (the helper path is fixed by SPEC.md §7 and the polkit action; AUR commenters may ask for `/usr/lib/laptux`), and false alarms about Python modules under `/usr/lib/laptux`.
- **Left as it was, on purpose:** `laptux.install` still enables `laptux-restore.service` and `laptux-shutdown.service`. Arch convention is not to enable services in packages, and AUR commenters may raise it. Without the restore unit, a charge limit that the firmware does not keep across a reboot is lost at every boot without a word. The install message now names both units.


Branch `docs/asus-vivobook-16-report`. The maintainer passed on one screenshot of the "My device" page from a user's ASUS Vivobook 16 V3607VU on Omarchy (16 December 2026) and asked to record it. `docs/hardware/asus.md` lists what it shows: the model name, BIOS `V3607VU.303`, the 80 % charge limit held by the firmware, three power modes, the NVIDIA GPU state, keyboard backlight levels and the BIOS settings page.
- **Still unverified** (SPEC.md §9): the screenshot shows readings only. No setting was seen being written, and reboot and resume were not checked. The README support rows, `docs/vendors/asus.md` and `docs/hardware/README.md` say so.
- **The user's suggestion:** publish `laptux` to the AUR (the name is free): `source=()` with the release tarball and `sha256sums`, no `$startdir/../..` in `package()`, and a `.SRCINFO`. Not started; it waits for the maintainer.
- **Kit gap:** `tools/hardware_test.py` checks the charge limit from the command line only for MSI (`msi_checks`). On ASUS and other brands with `charge_control_end_threshold` only the app question covers it. Making that check generic is proposed, not done.
- **Next:** ask the user for a kit run (`python3 tools/hardware_test.py --lang id`) or the hardware report form, then add the real fixture and mark the model `verified` only if the checks pass.

## 2026-12-09: every brand's Windows app named, not Lenovo Vantage alone

Branch `docs/name-every-vendor-app`. The maintainer found "Windows-only vendor apps such as Lenovo Vantage" one-sided and asked to name the apps of every brand. The README tagline, both "Why" sections (now with a brand → Windows app table), the AppStream description and keywords, CONTRIBUTING, the bug report form and the `install.sh` prompt name them in alphabetical order of brand. The GitHub repo description was brought up to date as well (it still said "Lenovo today").

## 2026-12-09: v0.2.0 released

The maintainer pushed the tag `v0.2.0` on `main` (000f5d7) themselves. The Release workflow (run 48293414673) passed every CI job and published https://github.com/aangandhika/laptux/releases/tag/v0.2.0 as `github-actions[bot]`.
- The maintainer wants the release title to be the bare tag, as Orca does (`v1.4.301`). The v0.2.0 release was renamed from "Laptux 0.2.0" to `v0.2.0`, and `release.yml` now titles every release with the tag.
- Files: `laptux_0.2.0_all.deb`, `laptux-0.2.0-1.fc45.noarch.rpm`, `laptux-0.2.0-1-any.pkg.tar.zst`, `laptux-0.2.0.tar.gz` and `SHA256SUMS`. All of them were downloaded again and pass `sha256sum -c`.
- **Next:** the Katana GF66 12UE run (`docs/hardware/msi.md`). Native-speaker review of the 15 machine-made catalogs is welcome.

## 2026-12-09: v0.2.0 prepared; every language complete

Branch `release/v0.2.0`. The maintainer asked to release v0.2.0 ("gas rilis v0.2.0"). Three gates stood in the way:
- **Translations:** the release gate needs every catalog complete. The 15 catalogs other than `en` and `id` missed 277 strings each; all are translated now (`make check-release` passes). They were translated in this session, not by native speakers, and the CHANGELOG asks for corrections. Each language keeps its existing terms and tone (German uses "Sie"), and "Silent" differs from "Quiet" wherever a vendor shows both.
- **Manual checklist on both laptops (SPEC.md §21):** the maintainer chose to release before the Katana GF66 run. SPEC.md records it; the gate stays for v1.0, and the release notes say only the IdeaPad Gaming 3 is verified.
- **Who tags (SPEC.md §19):** the tag is the maintainer's.

- CHANGELOG `[0.2.0] - 2026-12-09`. Screenshots retaken (the language grid shows the new translations).
- **Next:** merge, then push the tag `v0.2.0` from `main`. The release workflow runs every CI check, then publishes the `.deb`, `.rpm`, Arch package, source tarball and `SHA256SUMS`. Check the release page and its files afterwards.

## 2026-12-09: RPM and Arch packages in CI and releases; battery headline in the README

Branch `docs/readme-battery-headline`, after PR #40. The maintainer asked for a stronger README pitch for all-day Conservation mode plus a full battery when off, and for packages for other distributions, "or Flatpak or AppImage".

- README: one full-width Highlights card and a tagline line tell that story. README.id.md is in step.
- `packaging/rpm/build-rpm.sh` and `packaging/arch/build-arch.sh` build from the current commit and refuse a version that differs from `laptux/__init__.py`.
- CI jobs `rpm` (Fedora 45) and `arch` (Arch Linux) build, install, smoke-test and remove the packages, as `package` does the `.deb`.
- `release.yml` calls `ci.yml` (`workflow_call`) and attaches the three packages, the source tarball and `SHA256SUMS`.
- No Flatpak, Snap or AppImage, per SPEC.md §16: the root helper, polkit policy and systemd units must be on the host. A README FAQ entry explains it.
- **Next:** the first tagged release with all three packages (`v0.2.0` has not been tagged yet; needs the maintainer's go). Then the Katana GF66 12UE run.

## 2026-12-09: Charge to full while off checked on the IdeaPad Gaming 3; PK-X13 done

Branch `docs/pk-x13-hardware-check`, after PR #38. The battery went from 60 % to 94 % during two shut downs. The journal shows both halves:
- `lifted battery.charge_mode (conservation)` at each power off.
- `restored battery.charge_mode = conservation` at each start, with no ordering cycle.

The results are in `docs/hardware/lenovo.md`, and PK-X13 is done.

- **Next:** the Katana GF66 12UE run (`docs/hardware/msi.md`).

## 2026-12-09: ordering cycle dropped both systemd units

Branch `fix/systemd-ordering-cycle`. The first real shut down with Charge to full while off lifted nothing. The journal: `laptux-restore.service` and `laptux-shutdown.service` were `After=` power-profiles-daemon, which AnduinOS orders `After=multi-user.target`; systemd broke the cycle by deleting the Laptux job, at every boot (restore never ran on this laptop) and at the power off.

- Both units are now ordered only after `systemd-modules-load.service` (and `local-fs.target` for the shutdown unit). `tests/test_units.py` fails on the old units.
- The kit's `--after-reboot` checks that `laptux-restore.service` really started (`ExecMainStartTimestampMonotonic`).
- **Next:** install, shut down with Conservation mode on and the charger in, start: above 60 %, Conservation mode on again, no ordering cycle in `journalctl -b`. Then tick PK-X13's last step and mark it done.

## 2026-12-09: Charge to full while off (PK-X13)

Branch `feat/full-charge-when-off`. The maintainer asked for Conservation mode to stay on while the laptop runs and still charge to 100 % while it is off, without turning it off before every shut down as on Windows.

- `laptux/core/offcharge.py`; `state.json` keys `full_charge_off` and `lifted`; helper commands `set-full-charge-off on|off` and `shutdown`; restore puts lifted values back even with restoring off.
- `laptux-shutdown.service` (oneshot, `RemainAfterExit=yes`, only `ExecStop=`), installed and started by every package and `install.sh`; the kit checks that it is active.
- Battery page switch "Charge to full while off", off by default, with a warning dialog before it turns on (the maintainer asked for both). GUI smoke test 41/41, `id.po` complete. SPEC.md §11.6, §13, §16, §17; docs in `docs/vendors/generic.md`.
- **Next:** the real-hardware check on the IdeaPad Gaming 3 (PK-X13 last step): shut down with Conservation mode on and the charger in, then start; record it in `docs/hardware/lenovo.md` and mark PK-X13 done.

## 2026-12-09: IdeaPad Gaming 3 15ACH6 verified

Branch `docs/ideapad-gaming-3-verified`, after PR #35. From 50 % with the charger in and Conservation mode on, charging stopped at 60 % and stayed at 0 W (logged every 30 s; `docs/hardware/lenovo.md`). With that, section 4 of the checklist passed, and the model is `verified` in `docs/hardware/`, `docs/vendors/lenovo.md` and both READMEs. Other Lenovo models stay unverified.

- **Next:** the Katana GF66 12UE run (`docs/hardware/msi.md`), which needs the msi-ec DKMS driver and Secure Boot off.

## 2026-12-09: uninstall check; TryExec in the Start at login entry

Branch `fix/autostart-tryexec`, after PR #34. The uninstall on the IdeaPad removed every system file (checklist section 6), and the reinstall from the `.deb` worked. The tray copy kept running until it was quit, and the per-user files stayed (`~/.config/laptux/`, the autostart entry).

- **Autostart:** systemd's `systemd-xdg-autostart-generator` already skips an entry whose `Exec` program is missing (tried on the laptop). `set_autostart()` now writes `TryExec` too, for session managers that only check that key. No migration of older entries: no release wrote them. The GUI smoke test checks the entry (35 checks).
- **Next:** the Conservation mode stop level from below 60 %, then `verified`.

## 2026-12-09: IdeaPad Gaming 3 restore checks and report

Branch `docs/ideapad-restore-checks`, after PR #33. `docs/hardware/lenovo.md` has the third run (40 passed, 0 failed, 2 skipped), the NVIDIA line checked by hand, `--suspend` and `--after-reboot` (Conservation mode kept and restored), and Start at login.

- **Brightness at 100 % after a reboot** was not Laptux. `amdgpu` and `nvidia` raced for the DRM card number, so the backlight name changed between boots and systemd-backlight found no saved value. The fix on the laptop is `softdep nvidia pre: amdgpu` in `/etc/modprobe.d/`, with nvidia's own softdeps repeated, and it is noted in the report.
- **Kit results:** run from a checkout, the kit writes its folder next to itself (`tools/`); `.gitignore` now ignores `tools/laptux-test-*`.
- **Next:** the uninstall (checklist section 6) and the Conservation mode stop level from below 60 %, then `verified`. The Katana GF66 run is still to come.

## 2026-12-09: GPU state colours (maintainer's choice)

Branch `feat/gpu-pill-colors`, after PR #32. Third kit run on the IdeaPad (after PR #32): 40 passed, 0 failed, 2 skipped (the NVIDIA line, then checked by hand: "Active" while `nvidia-smi -l 1` ran, "Sleeping" again about 9 s after it stopped; and "Start at login", left for the reboot check). Not yet in `docs/hardware/lenovo.md`: it goes in with the suspend and reboot results.

- **Colours:** the maintainer found "Active" in yellow and "Sleeping" in green confusing during a game on the charger, and chose: sleeping grey, active yellow on battery, active green on the adapter. `summary.gpu_state(gpu, ac)` gives the label and colour for the dashboard and the Performance page (`tests/test_summary.py`); an active integrated GPU stays grey. The kit's question and the manual checklist name the colours.
- **Next:** `--suspend`, then a reboot (Start at login, `--after-reboot`), then the hardware report PR with runs three to five, then the uninstall.

## 2026-12-09: second IdeaPad Gaming 3 run; Fan mode hidden there, the kit opens the app

Branch `fix/ideapad-gaming-3-fan-mode`, after PR #31. The kit ran again on the laptop with the `.deb` built from `f089bbb`: 19 passed, 3 failed, 24 skipped (`docs/hardware/lenovo.md`, "Second run").

- **CLI:** every check passes, the charge modes and Fn Lock included (they timed out in the first run).
- **Fan mode:** `fan_mode` accepts 1 and 4 but always reads `0`, also written straight to sysfs and read every second for 8 s. The firmware ignores it, so `devices.toml` disables `fan.mode` for this model. The real fixture keeps its recorded `fan_mode`; `IdeapadGaming3Recorded.test_fan_mode_hidden_where_the_firmware_ignores_it` checks the setting is hidden, and the kit's fan mode checks are now tested on `ideapad-legacy` (`IdeaPadWithFanMode`).
- **Kit:** `open_app()` starts `laptux-gui` in its own session before the questions (a Laptux in the tray shows its window instead); on a recorded laptop, or when it cannot start, it says how to open the app. The second run skipped every app question waiting for the window.
- **Kernel log:** the boot warning is `__warn_thunk` (unpatched return thunk) while `nvidia_modeset` loads: not Laptux.
- **Next:** rerun the kit with `main` for the questions in the app, then `--after-reboot`, `--suspend` and the uninstall.

## 2026-12-09: real IdeaPad Gaming 3 fixture and hardware report

Branch `fixture/ideapad-gaming-3-real`, after PR #30.

- **Fixture:** `tests/fixtures/sysfs/lenovo/ideapad-gaming-3-real/`, the capture from the first run as recorded (`synthetic = false`), plus a `[demo]` table with the D-Bus and tool values from `laptux list --json` of the same run (the capture records sysfs only). In demo mode it gives the same seven settings, values, backends and choices as the laptop. `test_lenovo_parity.IdeapadGaming3Recorded`, `test_lenovo.IdeapadGaming3Recorded` and `test_hardware_test.IdeaPadRecorded` run on it. The synthetic `ideapad-gaming-3` stays the default demo profile; unlike the laptop it has a keyboard backlight and Always-on USB but no `fan_mode`.
- **Found on the real tree:** battery maker and model arrive as hex text (`0x4C 0x32 …`); `power_supply.battery_name()` decodes them ("SMP L20M3PC2") for the Battery page. DYTC is missing; `platform_profile` comes from `lenovo-wmi-gamezone` with `custom`, under power-profiles-daemon.
- **Kit:** `KERNEL_LOG` keeps the headline of kernel warnings (the run kept only a module list of one at 6 s); the keyboard backlight and Always-on USB questions are asked only when the setting exists; Lenovo fan modes are tried through the CLI (not `2`, Dust cleaning) and asked about.
- **Report:** `docs/hardware/lenovo.md` has the DMI table, what Linux 7.0 offers, the results and what is still to do. Status stays unverified.
- **Next:** rerun the kit on the laptop with `main`, then `--after-reboot`, `--suspend` and the uninstall; Rapid Charge, mic mute, "My device" and the NVIDIA line in the app. The Katana GF66 run is still to come.

## 2026-12-09: first real-hardware run (IdeaPad Gaming 3 15ACH6) and its fixes

Branch `fix/lenovo-hardware-findings`. The kit ran on the maintainer's IdeaPad Gaming 3 15ACH6 (82K2, BIOS H3CN32WW V2.02, kernel 7.0.0-48) with AnduinOS 2.0.6 installed (not live), with the `.deb` built from `374e65a`: 30 passed, 9 failed, 4 skipped. The archive stays with the maintainer (`~/laptux-hasil-tes/` on that laptop).

- **Six CLI failures were the kit, not the hardware:** every `laptux set` of a privileged setting timed out (exit 124 after 300 s) because the polkit window opened behind the terminal. polkit's `auth_admin_keep` is kept per calling process, so each `laptux set` asks again (the app asks once). The kit now says when a password window opens and what to do after a timeout.
- **Touchpad lock-out (fixed):** this laptop has no `VPC2004:00/touchpad`, so the touchpad goes through GNOME. Turning it Off left the maintainer without a pointer until a mouse was found. SPEC.md §11.5 and `Feature.takes_away_pointer()`: the app now shows "Keep this change?" with a 15 s countdown (`widgets.KeepChangeDialog`); Enter, Escape and the countdown undo it. GUI smoke test 34/34.
- **Fn+Esc:** `fn_lock` in sysfs follows Fn+Esc (watched 0→1→0→1 with the Esc LED) and the app's switch followed within 3 s when tried again. The failure during the run most likely came from a switch waiting for an unanswered password window (`Binding.sync` skips busy settings). The question now says so; not changed in code.
- **Kit answers:** an arrow key put `ESC [ D` into a note. `readline` now edits the line and `plain()` removes escape sequences. The Backends question now says the page is a read-only list.
- **Kernel log** (`dmesg` taken through pkexec afterwards): `ideapad_acpi` says "Unknown keyboard type: 1", "Keyboard backlight control not available", "DYTC interface is not available" and "conservation_mode attribute has been deprecated, see charge_types". `lenovo_wmi_other` loads but there is no fan target for curves.
- **Next:** unpack the capture as `tests/fixtures/sysfs/lenovo/ideapad-gaming-3-real/` (`synthetic = false`) and write `docs/hardware/lenovo.md` from the archive; run the kit again with this branch for the CLI checks, the touchpad countdown, mic mute, "My device" without demo mode and the GPU Sleeping/Active line, then `--after-reboot` and `--suspend`. The Katana GF66 run is still to come.

## 2026-12-05: hardware test kit; Lenovo and MSI first

- **Maintainer's priority:** Lenovo and MSI first, the laptops the maintainer owns (IdeaPad Gaming 3 15ACH6, Katana GF66 12UE). PK-X05 to PK-X12 stay in the roadmap but are not started until the maintainer asks. Their code is complete; what is missing is the real-hardware run (`docs/hardware/lenovo.md`, `docs/hardware/msi.md`).
- **Test kit:** `tools/hardware_test.py` (PR #28), standard library only. It collects what a report needs, tries every setting through the CLI and reads it back from sysfs, asks the rest (`--lang id`), puts every setting back, and has `--after-reboot` and `--suspend`. It runs from a live session on a USB stick next to the `.deb`. `tests/test_hardware_test.py` runs it on the IdeaPad and MSI fixtures with the CLI in-process.
- **The Katana GF66 is also the maintainer's Windows PC** (this development machine). The DKMS driver in a live session needs Secure Boot off; keep the BitLocker recovery key at hand (noted in `docs/hardware/msi.md`).
- **Next:** when the maintainer brings back the `.tar.gz` files: unpack the captures as `tests/fixtures/sysfs/<vendor>/<model>-real/` (`synthetic = false`), write the results into `docs/hardware/`, open issues or fix what failed, and mark a model `verified` only where its checklist section passed. The release gate from the Phase 5 entry still waits for the maintainer.

## 2026-12-05: PK-X04 (fan curve model and ASUS firmware curves) done

Branch `pk/pk-x04-asus-fan-curves`, at the maintainer's request. Research and decisions are in `docs/roadmap/packages/PK-X04.md`.

- **Curve value** (`laptux/core/curves.py`, SPEC.md §9): IDs `fan.cpu_curve`, `fan.gpu_curve`, `fan.mid_curve`, kind `curve`, text `firmware` or `TEMP:SPEED,…`. Checked by the feature and again by the manifest: point count, 0–120 °C, 0–100 %, nothing goes down, floor 20 % from 80 °C and 40 % from 90 °C (kept low because no ASUS factory curve was found published; a hardware report should confirm it).
- **ASUS** (`laptux/vendors/asus/fancurves.py`): through asusd's `xyz.ljones.FanCurves` (as the user, curves of the current power mode, signature taken from asusd's answer) or, without asusd, through the helper into `asus_custom_fan_curve` (persistent, rewritten at every restore, written again after Laptux changes the power mode: `model.REAPPLY_AFTER`, `registry.follow_ups()`). New fixture `asus/tuf-gaming-a15`.
- **App:** `laptux get/set/list/status`; a read-only curve row on the Devices page that follows changes. Editing in the app is PK-X05.
- **GUI smoke test:** waits for window rebuilds instead of fixed delays (it failed locally under load).
- 382 unit tests, GUI smoke 30/30, `id.po` 582/582.
- **Next:** `python3 tools/packages.py` suggests PK-X05 (the curve editor) and PK-X06 (Gigabyte); start one only when the maintainer asks. The release gate from the Phase 5 entry still waits for the maintainer.

## 2026-12-05: PK-X03 (software fan curves) done: decision approved, packages PK-X04 to PK-X12

Branch `pk/pk-x03-fan-curves`, at the maintainer's request. Research and a decision, no code.

- **Survey:** `docs/research/fan-curves.md`. ASUS (mainline) and Gigabyte (out of tree) let the firmware run a curve that software writes once; HP, Acer, Framework, Lenovo `fanX_target` and ThinkPad only take a speed, so a curve there needs a loop, and after a crash every one of them except the ThinkPad keeps the last speed. MSI's driver has no curve interface; Dell has only the boost.
- **Decision** in SPEC.md §16, **both stages approved by the maintainer** ("setuju tahap 1 dan 2"): stage 1 without a daemon (firmware-held curves through the helper or asusd, validated, restored after the power mode); stage 2 a systemd service that runs only while a curve is on, with `ExecStopPost=` hand-back, `WatchdogSec=`, suspend handling, sensor and ceiling checks, the ThinkPad watchdog and the conflict list. Everything else stays without a system daemon.
- **New packages** (SPEC §17, `docs/roadmap/`): PK-X04 curve model and ASUS (M, no dependency, the next one to start), PK-X05 GUI editor (M), PK-X06 Gigabyte (S), PK-X07 the service (L; ask the maintainer at its start whether loop curves begin as experimental), PK-X08 Framework, PK-X09 Lenovo Legion, PK-X10 Acer, PK-X11 ThinkPad (S each), PK-X12 HP (S, `blocked` until an HP hardware report). Vendor pages and backend docstrings that pointed at PK-X03 name these packages now.
- **Next:** start a package only when the maintainer asks; `python3 tools/packages.py` suggests PK-X04. The release gate from the Phase 5 entry still waits for the maintainer.

## 2026-12-05: PK-V06 (HP and Dell business lines) done

Branch `pk/pk-v06-business`, at the maintainer's request. Research and decisions are in `docs/roadmap/packages/PK-V06.md`.

- **BIOS viewer for HP and Dell business models:** `hp-bioscfg` (HP ranges, Sure Start, SPM keys and identifier settings handled) and `dell-wmi-sysman` (values root-only; defaults shown instead).
- **Groups and words:** settings sorted into security, boot, virtualization, network, ports and devices, battery and power, other; plugin hook `BIOS_SETTINGS` for a vendor's value names (Dell's `PrimAcUse` and others).
- **Fixtures** `dell/latitude-7440`, `hp/elitebook-840` (synthetic). 350 unit tests, GUI smoke 30/30, `id.po` 565/565.
- **Decision:** no read of root-only values through the helper (its polkit message says "change"); a separate read program with its own action is a follow-up.
- **Next:** one package remains, PK-X03 (software fan curves, size L), which starts with research and an ADR. The release gate from the Phase 5 entry still waits for the maintainer.

## 2026-12-04: PK-X01 (BIOS settings viewer) done

Branch `pk/pk-x01-firmware-attributes`, at the maintainer's request. Research and decisions are in `docs/roadmap/packages/PK-X01.md`.

- **Read-only viewer** of `/sys/class/firmware-attributes`: `read_devices()` in `backends/generic/firmware_attributes.py`, `laptux bios [--json] [SEARCH]`, a "BIOS settings" page that exists only where a device does, and the settings in `report --capture`.
- **Secrets:** `authentication/` is never read; settings named like passwords, serial numbers, asset or ownership tags, UUIDs or CT numbers are skipped everywhere; values lose UUIDs and MACs.
- **Root-only values** (think-lmi, dell-wmi-sysman enumerations) are marked; `sudo laptux bios` shows them. No helper read and no writing yet.
- **Fix:** background results (`run_in_thread`) now come back at default priority instead of idle.
- 341 unit tests, GUI smoke 30/30, `id.po` 551/551.
- **Next:** two packages remain. PK-V06 (HP and Dell business lines, M) can start now; PK-X03 (fan curves, L) needs research and an ADR first. The release gate from the Phase 5 entry still waits for the maintainer.

## 2026-12-04: PK-V10 (Gigabyte AERO and AORUS) done

Branch `pk/pk-v10-gigabyte`, at the maintainer's request. Research and decisions are in `docs/roadmap/packages/PK-V10.md` (and `docs/research/gigabyte.md` from PK-V09).

- **Plugin** `laptux/vendors/gigabyte/`: naming and product lines; with the out-of-tree gigabyte-laptop-wmi, an experimental charge limit (60–100%) and fan mode (normal, silent, gaming) at either node (`aorus_laptop`, older `gigabyte_laptop`). Only `charge_mode`, `charge_limit` and `fan_mode` are in the manifest; never `debug_method`.
- **Generic:** labels for the module's hwmon channels; GigaCenter in the conflict list; the Charge thresholds group shows the Experimental badge and the backend's range.
- **Fixtures** `gigabyte/aorus-16x`, `gigabyte/aero-15` (synthetic). 326 unit tests, `id.po` 528/528.
- **Next:** three packages remain. `python3 tools/packages.py` suggests PK-X01 (BIOS settings viewer, size M), which PK-V06 waits for; PK-X03 (fan curves, L) needs research and an ADR first. The release gate from the Phase 5 entry still waits for the maintainer.

## 2026-12-04: PK-V05 (ASUS) done

Branch `pk/pk-v05-asus`, at the maintainer's request. Research and decisions are in `docs/roadmap/packages/PK-V05.md`.

- **Plugin** `laptux/vendors/asus/`: with asusd (asusctl 6.1+) and supergfxd, the charge limit and power mode go through asusd and the GPU mode through supergfxd over D-Bus (`busctl`, as the user, not persistent). Without them, `asus-wmi` through the generic backends.
- **Hands off:** a daemon that runs or is enabled but does not answer keeps its settings; Laptux shows no value, refuses changes and explains why. The generic backends never write those files.
- **Core:** `Feature.via` (the daemon a backend goes through); conflicts skip asusd/supergfxd for those settings. A fake D-Bus in the demo store (`dbus:<bus>:<member>`) tests the busctl parsing.
- **Fixtures** `asus/rog-zephyrus-g14`, `asus/vivobook` (synthetic). 311 unit tests, `id.po` 511/511.
- **Next:** four packages remain. `python3 tools/packages.py` suggests PK-V10 (Gigabyte AERO and AORUS, size M); PK-V06 waits for PK-X01. The release gate from the Phase 5 entry still waits for the maintainer.

## 2026-12-04: PK-V04 (Acer Predator and Nitro) done

Branch `pk/pk-v04-acer`, at the maintainer's request. Research and decisions are in `docs/roadmap/packages/PK-V04.md`.

- **Plugin** `laptux/vendors/acer/` for `acer-wmi` and `acer-wmi-battery` (Linux 7.4): power modes, sensors and the 80% health mode stay generic, with Acer's names (Eco, Quiet, Balanced, Performance, Turbo; "Limit to 80%"). The `acer` hwmon channels get CPU/GPU labels in the generic sensor list.
- **Maximum fan speed** (`fan.boost`, stable) on the Turbo fan mode of `pwm1_enable`/`pwm2_enable` (Linux 6.19+); custom speeds are never written.
- **Linuwu-Sense** (out-of-tree replacement for acer-wmi): its `battery_limiter` and `fan_speed` as experimental `battery.charge_mode` and `fan.boost`. Its other attributes are listed in `docs/vendors/acer.md` and not offered. Div Acer Manager Max joins the conflict list.
- **Fixtures** `acer/nitro-5`, `acer/predator-helios-16` (synthetic). 292 unit tests, `id.po` 489/489.
- **Next:** `python3 tools/packages.py` suggests PK-V05 (ASUS, size M). The release gate from the Phase 5 entry still waits for the maintainer.

## 2026-12-04: PK-V03 (Dell Alienware and G series) done

Branch `pk/pk-v03-dell`, at the maintainer's request. Research and decisions are in `docs/roadmap/packages/PK-V03.md`.

- **Plugin** `laptux/vendors/dell/` for `alienware-wmi` (AWCC): power modes, temperatures and fans stay generic; the plugin adds naming, Alienware and Dell G product lines, the "G-Mode" name for `performance` on the models with G-Mode (`devices.toml`), and driver checks. `dell-laptop` charging works through the generic backends on every Dell.
- **New feature IDs** (SPEC §9): `fan.cpu_boost` and `fan.gpu_boost`, 0–100 %, one per fan role, on `fan<N>_boost` (0–255). `fan.boost` stays the on/off switch. Stable, not persistent; the manifest allows only the boost files of the alienware-wmi WMI device. The Devices page has a `FanBoostBinding` (both roles, presets, one Apply).
- **Core changes:** `devices.toml` match fields take a list of patterns and model labels are translated; `low-power` next to `quiet` is called "Low power"; sensor readings with the same label are numbered. HP captures now keep the hwmon `name`.
- **Fixtures** `dell/alienware-m16`, `dell/g15` (synthetic). 262 unit tests, `id.po` 475/475.
- **Next:** `python3 tools/packages.py` suggests PK-V04 (Acer Predator and Nitro, size M). Dell follow-up: choosing the `custom` power mode through the platform-profile class interface. The release gate from the Phase 5 entry still waits for the maintainer.

## 2026-12-04: PK-V02 (HP OMEN and Victus) done

Branch `pk/pk-v02-hp`, at the maintainer's request. Research and decisions are in `docs/roadmap/packages/PK-V02.md`.

- **Plugin** `laptux/vendors/hp/` for `hp-wmi`: power modes (per board family: cool, quiet, low-power, balanced, performance) and fan speeds stay generic; the plugin adds naming (board ID as machine type), OMEN and Victus product lines and a driver check.
- **Maximum fan speed** (`fan.boost`, experimental per SPEC §17, never persistent) on `pwm1_enable` of the `hp` hwmon device: `0` maximum, `2` automatic, `1` manual shown as unknown and never written. The manifest allows only the hp-wmi hwmon device.
- **Found:** `hp-wmi` has `gpu_mux_mode` since July 2026 with different read and write forms; documented as a follow-up, not offered.
- **Fixtures** `hp/victus-16-d1`, `hp/omen-16-wf1` (synthetic). 232 unit tests, `id.po` 460/460.
- **Next:** `python3 tools/packages.py` suggests PK-V03 (Dell Alienware and G series, size M). The release gate from the Phase 5 entry still waits for the maintainer.

## 2026-12-04: PK-X02 (conflicts with other tools) done

Branch `pk/pk-x02-conflicts`, at the maintainer's request. Research and decisions are in `docs/roadmap/packages/PK-X02.md`.

- **`laptux/core/conflicts.py`** replaces the inline checks of `doctor.py` (same wording) and adds TLP without tlp-pd setting `platform_profile`, auto-cpufreq, TuneD without tuned-ppd, power-profiles-daemon with tuned-ppd, system76-power, asusd and supergfxd. Each conflict names the tool, the feature IDs and what to do.
- **Testable on fixtures:** service states come from one `systemctl is-active` and one `is-enabled` call, or from the demo store (`service:<unit>`, `enabled:<unit>`, `upower:ChargeThresholdEnabled`); configuration files are read through `SysfsRoot`.
- **Shown** as dashboard cards with a docs link, in `laptux status` (and `--json`) and in Diagnostics. 221 unit tests, GUI smoke test 27/27, `id.po` 457/457.
- **Next:** every small package is done. `python3 tools/packages.py` suggests PK-V02 (HP OMEN and Victus, size M). The 15 other languages are now at 68%; the release gate from the Phase 5 entry still waits for the maintainer.

## 2026-12-04: PK-V09 (Gigabyte and AORUS research spike) done

Branch `pk/pk-v09-gigabyte`, at the maintainer's request. A report, no code: [docs/research/gigabyte.md](research/gigabyte.md).

- **Mainline:** no Gigabyte laptop driver. `gigabyte-wmi` is a desktop mainboard temperature driver; laptops report DMI `sys_vendor` `GIGABYTE` (i8042 quirks). A Gigabyte laptop gets only the generic features.
- **Out of tree:** gigabyte-laptop-wmi (tangalbert919, GPL-2.0, maintained, not upstream) covers AERO, AORUS and 2025+ Gigabyte Gaming laptops: `charge_mode`/`charge_limit` (60–100), `fan_mode` 0–5, hwmon sensors, GPU boost, and a `debug_method` attribute that must never be used. The GNOME extension Battery-Health-Charging already drives its charge attributes.
- **Proposal:** new package **PK-V10** (Gigabyte AERO and AORUS, M): experimental charge limit and fan mode on that module, like msi-ec DKMS. Added to SPEC.md §17, the roadmap index and `docs/roadmap/packages/PK-V10.md`. `tests/test_roadmap.py` now reads the package list from SPEC.md §17.
- **Next:** `python3 tools/packages.py` suggests PK-X02 (conflicts with other tools, size S), the last small package; the vendor packages left are size M. The release gate from the Phase 5 entry still waits for the maintainer.

## 2026-12-04: PK-V08 (Framework) done

Branch `pk/pk-v08-framework`, at the maintainer's request. Research and decisions are in `docs/roadmap/packages/PK-V08.md`.

- **Plugin** `laptux/vendors/framework/` without backends: thresholds and charge behaviour (`cros_charge-control`, Linux 6.11+), the keyboard backlight (`chromeos::kbd_backlight`) and the EC sensors (`cros_ec_hwmon`, now shown as "EC") are all generic. The plugin names the laptop, shows the running EC firmware and has two dashboard checks: `cros_ec_lpcs` missing, and "The charge limit is kept by the Framework firmware".
- **Key finding:** when the EC has Framework's own charge-limit command, `cros_charge-control` refuses to load (unless `probe_with_fwk_charge_control`), so there are no standard thresholds; users set the limit in the BIOS setup or with `framework_tool`. Laptux explains that and sets no module parameters.
- **Fixtures** `framework/laptop-13-amd` (standard charge control) and `framework/laptop-12th-gen` (Framework's own limit), synthetic. 201 unit tests, `id.po` 438/438.
- **Fixed `tools/screenshots.py`:** the random hang noted under PK-V07 was the tool, not the app. When the window was not drawn yet at 2.5 s, `snapshot.to_node()` returned `None`, the `TypeError` was swallowed inside the GLib timeout and `application.quit()` never ran. It now retries every 0.5 s (up to 20 times) and always quits, printing the error.
- **Next:** `python3 tools/packages.py` suggests PK-V09 (Gigabyte and AORUS, a research spike: a report, not code). The release gate from the Phase 5 entry still waits for the maintainer.

## 2026-12-04: PK-V07 (Huawei and HONOR) done

Branch `pk/pk-v07-huawei`, at the maintainer's request. Research and decisions are in `docs/roadmap/packages/PK-V07.md`.

- **Plugin** `laptux/vendors/huawei/` for `huawei-wmi` (Linux 5.5+), matching DMI `HUAWEI` and `HONOR`: both brands share the driver (HONOR MagicBook X14/X16 2025 keys are in it). Thresholds come from the generic backends; `HuaweiFnLock` uses `/sys/devices/platform/huawei-wmi/fn_lock_state` and hides itself while it reads `-1`. Newer MateBooks need Linux 7.3 for Fn Lock (ACPI `\GFRS`/`\SFRS`), and the diagnostics say so.
- **Fixtures** `huawei/matebook-14` and `huawei/magicbook-x16` (synthetic), `tests/test_huawei.py`. 190 unit tests, GUI smoke test 26/26, `id.po` 434/434.
- **Note for screenshots:** in this WSL setup a single `tools/screenshots.py --shot` run sometimes hangs (any profile, also old ones). Running it again works; a stale `Xvfb :99` from a killed run can be removed with `kill`. The GUI smoke test and CI are not affected.
- **Next:** `python3 tools/packages.py` suggests PK-V08 (Framework, size S). The release gate from the Phase 5 entry still waits for the maintainer.

## 2026-12-04: PK-V01 (Samsung Galaxy Book) done

Branch `pk/pk-v01-galaxybook`, the first roadmap package, started at the maintainer's request. Details and the research are in the package's session log (`docs/roadmap/packages/PK-V01.md`).

- **Plugin** `laptux/vendors/samsung/` for `samsung-galaxybook` (Linux 6.15+): Galaxy Book naming (`product_family` = model, `product_name` = model code), Samsung's power mode names (Silent, Quiet, Optimized, High performance; the generic labels would show `low-power` and `quiet` both as "Quiet"), Samsung hints for the stop threshold and the keyboard backlight, a dashboard warning when the driver is missing.
- **Firmware attributes:** generic `FirmwareAttributeToggle` in `backends/generic/firmware_attributes.py`; Samsung's `usb_charging`, `power_on_lid_open` and `block_recording` map to `usb.always_on` and the new IDs `power.on_lid_open` and `privacy.block_recording` (SPEC §9). Stable, never restored. The fixture keeps them behind the `/sys/class` symlink, so the helper's path guard is tested with it.
- **Plugin hook `CAPTURE`:** plugins list their driver files for `laptux report --capture`; the Lenovo (`VPC2004:*`) and MSI (`msi-ec`) patterns left `core/report.py`.
- **Fixture** `samsung/galaxy-book4-ultra` (synthetic), `tests/test_samsung.py`. 177 unit tests, GUI smoke test 26/26, `id.po` 428/428.
- **Next:** `python3 tools/packages.py` suggests the next package (now PK-V07, Huawei and Honor, size S). The release gate from the Phase 5 entry still waits for the maintainer.

## 2026-12-04: Phase 5 (docs and roadmap) finished: v1 is feature-complete

Branch `docs/f5-roadmap`. The maintainer approved Phase 5 on 2026-12-04. After this phase the v1 phases are done; what remains before the first release is the maintainer's test on real hardware and the translations (below).

**Done (SPEC §23 Phase 5)**

- **Roadmap:** `docs/roadmap/README.md` (index without status, workflow, package format, rules without hardware) and `docs/roadmap/packages/PK-V01.md` … `PK-X03.md`. Every source link was checked against the current kernel tree.
  - New facts compared with SPEC §17: `acer-wmi-battery` gives Acer a standard `charge_types` (Standard, Long_Life), and `cros_charge-control` gives Framework standard thresholds and `charge_behaviour`. The generic backends cover both.
  - `tools/packages.py` prints the table that `/lanjut-paket` shows (ID, title, size, status, steps ticked, dependencies) and suggests the next package (now PK-V01). `tests/test_roadmap.py` checks the format and the index.
  - `.claude/skills/lanjut-paket/SKILL.md` calls the script; SPEC §18 records it.
- **Vendor template:** `laptux/vendors/_template/` is a working plugin, never loaded by itself (names starting with `_` are skipped). `tests/test_template.py` loads it on the generic fixture. `tools/extract_strings.py` skips it, so it adds no strings to translate. `docs/vendors/_template.md` is the page skeleton. CONTRIBUTING has "Adding a vendor".
- **Issue forms:** "Device support request" (`laptux report --json`, optional capture archive, SPEC §11.7); the hardware report lists the MSI settings and restore. The labels the forms use (`triage`, `device-support`, `hardware-report`, `i18n`) did not exist on GitHub and were created.
- **Testing:** `docs/testing/manual-checklist.md` (the release gate), `docs/hardware/README.md` and `docs/hardware/lenovo.md` next to `msi.md`.
- **README:** a support table per brand and series with the support level (verified, unverified, experimental), links to the roadmap and the device support form; README.id.md has the same table. Package and AppStream descriptions mention MSI.
- **Screenshots** retaken with `make screenshots`; new `msi-dkms.png` (the Katana's experimental settings), also in `tour.gif`. `tools/screenshots.py` shots take `experimental=True`.
- **CI:** the `.deb` is built, installed and purged in an `ubuntu:26.04` container (SPEC §15, §21), without Recommends.
- **SPEC §21:** every criterion with a test is ticked. Phases 2–5 are marked done.

**v1 summary**

- Generic backends for any brand; Lenovo plugin with parity tests; MSI plugin with the experimental tier; helper with write manifests; `laptux report` and capture; demo mode on seven fixtures; 17 languages (English and Indonesian complete).
- Tests: 162 unit tests, GUI smoke test 26/26, CI on Python 3.11–3.15 and the Ubuntu 26.04 package job.

**Waiting for the maintainer**

1. **`/lanjut-paket` without an argument** (SPEC §21): the skill can only be started by the maintainer. It should show the twelve packages and suggest PK-V01. Tick the box in SPEC §21 afterwards.
2. **The release gate:** `docs/testing/manual-checklist.md` on both laptops with AnduinOS 2.0. Results go to `docs/hardware/lenovo.md` and `docs/hardware/msi.md`, captures become real fixtures, and only then may a model be `verified`. On the Katana the official kernel's msi-ec will most likely not load (EC 1583EMS1.111); the DKMS driver is needed even for the charge limit.
3. **Translations:** the 15 other languages are at about 75% (`make check-release` must pass before a release).
4. **The release itself:** version number (SPEC §22 is open: default one minor step, 0.3.0), tag by the maintainer (SPEC §19), `docs/RELEASING.md`.

**Verify**

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 make check lint typecheck deb
powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 xvfb-run -a dbus-run-session -- python3 tests/gui_smoke.py
powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 python3 tools/packages.py
```

## 2026-12-04: Phase 4 (MSI plugin) finished, waiting for approval of Phase 5

Branch `feat/f4-msi`. It is merged once CI passes; Phase 5 (docs and roadmap) starts only after the maintainer approves. The maintainer decided on 2026-12-04: no early Lenovo pre-release, the first release waits for v1.

**Done (SPEC §11.3, §23 Phase 4)**

- **Plugin** `laptux/vendors/msi/`:
  - `__init__.py`: `VENDOR` (DMI `Micro-Star International` / `MICRO-STAR INT`, as the kernel driver matches), `BACKENDS`, `WRITE_MANIFEST` (only `msi-ec/{shift_mode,fan_mode,cooler_boost,webcam,fn_key}`), `LABELS`, `DISABLE`;
  - `ec.py`: the msi-ec DKMS backends, all `experimental`, none persistent;
  - `support.py`: naming (model from `product_name`, board as machine type), `MODULES`, `checks()`;
  - `devices.toml`: MSI product lines and the MS-1583 note (EC 1583EMS1.111 needs DKMS even for the charge limit).
- **Facts from the driver sources** (mainline `drivers/platform/x86/msi-ec.c` and MControlSuite/msi-ec main):
  - mainline msi-ec only hooks the battery: no `/sys/devices/platform/msi-ec`;
  - in DKMS debug mode the platform device exists for unsupported firmware, so every backend checks its own attribute;
  - the EC stores one threshold: start is always stop − 10, stop range 10–100. The plugin hides the start threshold (`DISABLE`).
- **Experimental features, one setting per process** (`registry.set_experimental()`): from `ui.json` `experimental_features` in the GUI and CLI, `laptux --experimental` for one command, `laptux-helper set --experimental` from callers, never in restore. Without this the helper (which resolved with experimental on) could pick the shift mode while the GUI showed `platform_profile`. SPEC §10 records the flag.
- **GUI:** Settings → Advanced → "Experimental features" with the SPEC §14 warning (`Adw.AlertDialog`, `Adw.MessageDialog` on libadwaita 1.4), the window rebuilds like a language switch; "Experimental" badges; dashboard notices (`doctor.notices()`: vendor checks with a `url` or a warning) with "Learn more"; Fn/Windows keys and Cooler Boost on the Devices page; a toast after a value with a `warning()` (fan mode `silent`).
- **Fixtures:** `msi/msi-mainline` (GF63 Thin 11UC, EC 16R6EMS1.104: only the stop threshold) and `msi/msi-dkms` (Katana GF66 12UE, G2_1: every experimental setting, `msiacpi::kbd_backlight`, power-profiles-daemon). Both synthetic.
- **Tests:** `tests/test_msi.py` (30 tests). 148 unit tests, GUI smoke test 26/26, `id.po` 415/415, `.deb` contains the plugin and both fixtures.
- **Docs:** `docs/vendors/msi.md`, `docs/hardware/msi.md` (expected behaviour of the maintainer's Katana and the test steps for AnduinOS), ARCHITECTURE, CONTRIBUTING, README, README.id.md, CHANGELOG, SPEC §10 and §11.3, CLAUDE.md.
- **Also fixed:** the Battery page described two thresholds on laptops with only a stop threshold; the README named the demo profile `generic` instead of `generic-only`.

**Notes for later**

- **MSI support status:** unverified until the Katana test on AnduinOS lands in `docs/hardware/msi.md`. That test also tells whether the EC keeps experimental settings across reboots (Laptux does not restore them).
- **Not used yet:** `webcam_block`, `super_battery`, and the msi-ec CPU/GPU temperatures and fan speeds (not hwmon; SPEC §11.1 reads hwmon only). A sensor hook for vendor plugins would bring the MSI fan speeds to the Performance page.
- **Power mode with the switch on:** the shift mode replaces power-profiles-daemon in Laptux; GNOME's quick settings keep their own power mode. Documented in `docs/vendors/msi.md`.
- **Phase 5:** `vendors/_template/`, CONTRIBUTING "Adding a vendor", the README support table (MSI rows are already in), the issue form, `docs/testing/manual-checklist.md`, the roadmap packages, the screenshots (MSI not shown yet). Before a release the 15 other languages need the new strings (75% now).

**Verify**

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 make check lint typecheck deb
powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 xvfb-run -a dbus-run-session -- python3 tests/gui_smoke.py
powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 python3 bin/laptux --demo-profile msi-dkms --experimental status
powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 python3 bin/laptux --demo-profile msi-mainline doctor
```

## 2026-12-03: Phase 3 (Lenovo plugin) finished, waiting for approval of Phase 4

Branch `refactor/f3-lenovo-plugin`, PR #11. It is merged once CI passes; Phase 4 (MSI) starts only after the maintainer approves.

**Done (SPEC §23 Phase 3)**

- **Plugin:** `laptux/vendors/lenovo/` holds:
  - `__init__.py`: `VENDOR`, `BACKENDS`, `LABELS`, `WRITE_MANIFEST`;
  - `ideapad.py`: the VPC2004 backends;
  - `support.py`: naming, `MODULES`, `checks()`;
  - `devices.toml`.
  - Core has no brand names left: `core/device.py`, `core/doctor.py` and `core/report.py` call the optional plugin hooks (documented in `core/plugins.py` and docs/ARCHITECTURE.md).
- **`devices.toml`** (`core/devices.py`):
  - `[[series]]` keyword rules;
  - `[[device]]` with glob `match` on `product_name`, `product_version`, `product_family` and `board_name`;
  - `notes` (translated, extracted by `tools/extract_strings.py`), `disable` and `labels`.
  - One model so far: the IdeaPad Gaming 3 15ACH6 MUX note.
- **Labels:** generic wording is brand-neutral ("Long life", "Fast charging"). Lenovo gets "Conservation mode", "Rapid Charge" and the Fn+Q and Fn+Space hints through `LABELS`.
- **Parity:** `tests/test_lenovo_parity.py` covers every setting of `docs/AUDIT.md` §5 on the four Lenovo fixtures, plus the command backends outside demo mode. 118 tests; GUI smoke test 21/21.
- **Fix:** `custom` from `platform_profile_choices` is shown as a state and never offered. The kernel refuses it on `/sys/firmware/acpi/platform_profile`.
- **Fixture:** `legion-5` has the `lenovo-wmi-gamezone` modes from the kernel docs (`max-power` is marked in the manifest as a newer-model mode).
- **Docs:**
  - `docs/vendors/lenovo.md` (from `docs/HARDWARE.md`) and `docs/vendors/generic.md`;
  - ARCHITECTURE and CONTRIBUTING updated;
  - screenshots retaken.

**Notes for later**

- **Lenovo support status:** stays unverified until a real-hardware report lands in `docs/hardware/`. All Lenovo fixtures are `synthetic = true`.
- **Demo mode:** `CommandFeature` picks the first backend class whose ID is in the demo store. On `legion-5` the GPU mode values are envycontrol's, but the backend shown is `PrimeSelect`. This affects the demo only.
- **Phase 4 (MSI):**
  - the plugin;
  - fixtures for msi-ec mainline and DKMS;
  - the "Experimental features" switch (§11.5);
  - `docs/vendors/msi.md` and `docs/hardware/msi.md`, with the Katana GF66 12UE DKMS note (SPEC §11.3).
  - Use `docs/vendors/lenovo.md` as the model for the vendor page.

**Verify**

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 make check lint typecheck deb
powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 xvfb-run -a dbus-run-session -- python3 tests/gui_smoke.py
powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 python3 bin/laptux --demo --demo-profile legion-5 status
```

## 2026-12-03: Phase 2 (core, generic backends, helper, report) finished, waiting for approval of Phase 3

Branch `refactor/f2-core`, PR #10. It is merged once CI passes; Phase 3 starts only after the maintainer approves.

**Done (SPEC §23 Phase 2)**

- **Layout (§8):**
  - `laptux/core/`: `sysfs` (SysfsRoot, `LAPTUX_SYSFS_ROOT`, write guard), `features`, `model`, `registry`, `plugins`, `manifest`, `fixtures`, `report`, and the shared services.
  - `laptux/backends/generic/`, `laptux/vendors/lenovo/`, `laptux/helper/`, `laptux/cli/`, `laptux/ui/`.
- **Registry:** matching vendor plugins first, then generic. The Lenovo `conservation_mode` backend steps aside when the standard `charge_types` exists. The tier (`stable`/`experimental`) is on every backend.
- **IDs (§9):** they follow the SPEC. The thresholds are two features, written in a safe order (`registry.write_order`) by the CLI, the GUI, the helper and the restore service.
- **Helper (§10):** write manifests for generic and Lenovo; `sysfs.guarded()` checks the path segment by segment and that its real location stays inside `/sys`; trusted command mode; the environment root is ignored. Every refusal has a test.
- **Fixtures (§15):** `tests/fixtures/sysfs/<vendor>/<name>/` with `manifest.toml` and `tree.toml` (text, because of Windows paths). Five fixtures: four Lenovo and `generic-only`. Demo mode uses them, and `make install` ships them.
- **Generic §11.1:**
  - hwmon sensors: CLI, and the GUI refreshes them every 2 s while visible;
  - the backend diagnostics on the System page.
- **Report §11.4:**
  - `laptux report`, with `--json` and `--capture` (allow-list, redaction, fixture format);
  - `laptux list` shows the tier;
  - the CLI never loads GTK (tested).
- **Tests:** 90 unit tests, the GUI smoke test 20/20, probing under 300 ms per fixture.

**Left for later phases, on purpose**

- **The "Experimental features" switch** in Settings (§11.5, `ui.json` `experimental_features`) arrives in Phase 4 with the first experimental backends (msi-ec). The registry already filters the tier.
- **Phase 3 (Lenovo plugin):**
  - `devices.toml` and label overrides ("Conservation mode" for `battery.charge_mode`);
  - the Lenovo checks still in `core/doctor.py` move into the plugin;
  - `docs/vendors/lenovo.md` (from `docs/HARDWARE.md`);
  - parity tests for every feature in `docs/AUDIT.md`.
- **CI in an Ubuntu 26.04 container** (§15): CI still runs on the `ubuntu-24.04` runner, with install and removal of the `.deb`.

**Verify**

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 make check lint typecheck deb
powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 xvfb-run -a dbus-run-session -- python3 tests/gui_smoke.py
powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 python3 bin/laptux --demo report
```

## 2026-12-03: Phases 0 and 1 finished, waiting for approval of Phase 2

**State of `main`**

- **Phase 0:** the agent kit, the tooling and the audit (`docs/AUDIT.md`) are in place.
  - `tools/wsl.ps1` passes Linux flags through verbatim.
  - Make targets: `venv`, `typecheck`, `demo`, `check-release`. `deb` builds in `~/.cache/laptux-build/`.
- **Phase 0 follow-ups:**
  - mypy is clean and required in CI.
  - Translation gates: English is the source and default language and always complete. `po/id.po` must be complete to merge. Every catalog must be complete to release (`make check-release`).
  - Python 3.11 minimum; CI tests 3.11 to 3.15.
  - The maintainer's decisions are in SPEC.md.
- **Phase 1, identity:**
  - The code, packages, metadata and docs use the identity in SPEC.md §7.
  - Version 0.2.0.
  - The SPEC §14 disclaimer appears in the About dialog, the Settings page and both READMEs.
  - The icon is the maintainer's choice: a bright laptop with a penguin head in profile above a slider.
  - The `.deb` root directory is mode 0755.
  - CI checks CRLF line endings, `100755` modes and `.deb` removal.
  - The repository is `aangandhika/laptux`. Its topics and the app keywords name the laptop brands and the vendor apps that Laptux replaces.
- **Translations:** 15 catalogs other than `id` only miss the disclaimer. That is fine until the release gate.

**Local setup on the maintainer's PC**

- The repo is at `C:\Users\dhika\projects\laptux`. The WSL2 distro `Ubuntu-26.04` has the apt packages, and the venv is `~/.venvs/laptux`.
- `origin` fetches from `https://github.com/aangandhika/laptux.git` and pushes over SSH to `git@github.com:aangandhika/laptux.git`. Both settings, `remote.origin.pushurl` and `core.sshCommand` (Windows OpenSSH), are repo-local.
- The agent merges its own PR with `--rebase` once every check passes (SPEC §19).

**Screenshots:** every image in `docs/screenshots/` was retaken with `make screenshots` (`tools/screenshots.py`). In WSL it needs the fonts Adwaita Sans and Noto; on the maintainer's PC they were extracted without sudo into `~/.local/share/fonts/laptux-screens`. Retake them again in Phase 5.

**Next: Phase 2** (`refactor/f2-core`), after the maintainer approves (SPEC §23).

1. `SysfsRoot`, the feature model, the registry (vendor first, then generic), `write_manifest` and the new helper (SPEC §10).
2. Generic backends (§11.1), with the demo profiles converted into fixtures under `tests/fixtures/sysfs/`.
3. `laptux report` with `--capture` and redaction.

Lenovo must keep working at the end of the phase (the baseline tests pass).

**Verify the current state**

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 make check lint typecheck deb
powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 xvfb-run -a dbus-run-session -- python3 tests/gui_smoke.py
```
