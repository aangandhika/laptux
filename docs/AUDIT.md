# Phase 0 audit

Audit of `aangandhika/lenovo-control` at commit `8fe3faa` before it becomes Laptux. Written on 2026-12-03 for [SPEC.md](../SPEC.md) §23, Phase 0. Phase 0 changed development tooling only, not application code.

## 1. Summary

- **Version:** 0.1.0, released 2026-11-30. `CHANGELOG.md` already has an *Unreleased* section. Proposed next version: **0.2.0** (one minor step, SPEC §22).
- **Code:** about 6,100 lines of Python in `lenovo_control/`: 22 non-GUI files and 8 GUI files. Plus a Makefile, `install.sh`, and deb, RPM and Arch packaging.
- **Features:** 12 setting IDs served by 17 backend classes. All of them map onto SPEC §9 IDs (§5 below). The app has no hwmon sensors yet.
- **Tests:** 44 unit tests pass in about 1 s on Python 3.14.4 in WSL2. Ruff passes. mypy (new in Phase 0) reports **8 errors** in existing code. The translation check passes (17 languages × 329 strings).
- **Identity:** "lenovo" appears in about 75 tracked files. Most hits are source references in the `.po` files. §4 lists every identity and where it lives.
- **Helper:** it already follows the core of SPEC §10. Missing: the `realpath` check, absolute tool paths and a clean environment (§6).
- **Name:** `laptux` is free in AUR, Arch, Debian, Ubuntu, Fedora, PyPI, Flathub, Snap and GitHub (§12). Every target distribution ships Python ≥ 3.12 (§9).
- **MSI test laptop:** Katana GF66 12UE (board MS-1583). The mainline `msi-ec` driver most likely does **not** support its EC firmware; only the DKMS driver does (§13).

## 2. Environment check (SPEC §5)

| Check | Result |
|---|---|
| `wsl -l -v` | `Ubuntu-26.04`, VERSION 2. A `docker-desktop` distro is also present. |
| `tools/wsl.ps1 uname -s` / `pwd` | `Linux` / `/mnt/c/Users/dhika/projects/laptux` (the repo moved there from `src\laptux` on 2026-12-03) |
| `git --version` | 2.52.0.windows.1, repo `core.autocrlf=false`, `core.eol=lf` |
| `gh auth status` | logged in as `aangandhika`, ADMIN on the repo |
| WSL distro | Ubuntu 26.04.1 LTS, WSL kernel 6.18.58.1, Python 3.14.4, `python3-gi` 3.56.2, `make`, `dpkg-dev`, `fakeroot`, `appstreamcli` |
| Missing in WSL (needs `sudo`) | GTK 4 and libadwaita typelibs, `gettext`, `shellcheck`, `python3-venv`, `xvfb`, `desktop-file-utils` |
| Dev virtualenv | `~/.venvs/laptux` (`--system-site-packages`), ruff 0.17.6, mypy 2.4.1. Because `python3-venv` is missing, it was created with `--without-pip` and pip 26.3 was bootstrapped from the official `pip.pyz`. Once `python3-venv` is installed, `make venv` works the standard way. |

The apt candidates on Ubuntu 26.04 are GTK 4.22.4 and libadwaita 1.9.1.

## 3. Tooling changes made in Phase 0

| File | Change |
|---|---|
| `.gitattributes` | Explicit `binary` rules for images (`gif`, `jpeg`, `webp`, `ico`), `.mo` files and archives. `git add --renormalize .` changed no other file, and no file in the index or work tree has CRLF. |
| `Makefile` | `VENV ?= $(HOME)/.venvs/laptux`. `PYTHON`, `RUFF` and `MYPY` come from the venv when it exists, otherwise from `PATH`, so CI is unaffected. New targets `venv`, `typecheck` and `demo`. `deb` now copies the tree to `BUILD_DIR ?= $(HOME)/.cache/laptux-build` before building. |
| `requirements-dev.txt` | New: `ruff==0.17.6`, `mypy==2.4.1`. Both were released more than 7 days ago. |
| `pyproject.toml` | `[tool.mypy]`: Python 3.11, all of `lenovo_control/` except `gui/`. |
| `tools/wsl.ps1` | Bug fix. The kit version had a `param()` block, so PowerShell read Linux flags as its own (abbreviated) parameters: `-c` failed (`python3 -c`, `bash -c`), `-e` and `-o` were "ambiguous", and `-v` and `-p` were silently swallowed. The script now passes `$args` through verbatim. Checked with `python3 -c`, `bash -c`, `-v`, `-p`, `--` and exit-code propagation. |
| `CLAUDE.md` | Filled in the *Commands* section. |

The `make demo` target name is now fixed (SPEC §5).

## 4. Identities containing "lenovo"

### 4.1 Names to rename in Phase 1 (SPEC §7)

| Identity | Current value | Where it appears | New value |
|---|---|---|---|
| Display name | `Lenovo Control` | `lenovo_control/__init__.py` (`APP_NAME`), `doctor.py` report header, GUI about/tray/settings strings, `.desktop` `Name`, metainfo `<name>`, polkit `<vendor>`, packaging descriptions, release title in `release.yml`, README, docs, issue templates, all `.po` files | `Laptux` |
| Repository URL | `github.com/aangandhika/lenovo-control` | `__init__.py` `HOMEPAGE`/`ISSUES`, metainfo `<url>` ×5, PKGBUILD, RPM spec, `build-deb.sh` `Homepage`, issue template `config.yml` ×2, `bug_report.yml`, README, CONTRIBUTING, SECURITY, SUPPORT | `github.com/aangandhika/laptux` |
| Python package | `lenovo_control` | the directory itself, every import, `pyproject.toml` (`known-first-party`), Makefile `PY_FILES` and `_installed.py`, `bin/*`, tests, `tools/extract_strings.py`, `release.yml`, `build-deb.sh` (version regex) | `laptux` |
| GUI command | `lenovo-control` | `bin/lenovo-control`, Makefile, `.desktop` `Exec`, `gui/app.py` (argparse `prog`, `--version`, autostart `Exec`), metainfo `<binary>`, RPM `%files`, `make demo` | `laptux-gui` |
| CLI | `lenovoctl` | `bin/lenovoctl`, Makefile, `cli.py` (`prog`, usage, examples, help text, error hints), `gui/app.py` message, metainfo `<binary>`, RPM `%files`, `ci.yml` smoke test, README, docs, issue templates, `install.sh` hints | `laptux` |
| App ID (also the GApplication D-Bus name, icon name and tray icon) | `io.github.lenovocontrol.LenovoControl` | `__init__.py` `APP_ID`, `data/*.desktop` and `*.metainfo.xml` (file names and `<id>`/`<launchable>`), icon file name, Makefile `APP_ID`, polkit `<icon_name>`, RPM `%files`, `tests/gui_smoke.py` (`.Test` suffix) | `io.github.aangandhika.Laptux` |
| Autostart entry | `~/.config/autostart/io.github.lenovocontrol.LenovoControl.desktop` | `gui/app.py` (`AUTOSTART_FILE`) | derived from the new App ID |
| Polkit action | `io.github.lenovocontrol.helper` | `data/polkit/io.github.lenovocontrol.policy.in` (file name and action), `50-lenovo-control.rules` | `io.github.aangandhika.Laptux.helper` (prefix from SPEC §7; the suffix is a proposal) |
| Polkit policy file | `/usr/share/polkit-1/actions/io.github.lenovocontrol.policy` | Makefile, RPM `%files` | `io.github.aangandhika.Laptux.policy` (proposal) |
| Polkit rule | `/etc/polkit-1/rules.d/50-lenovo-control.rules` | `data/polkit/`, Makefile, `install.sh`, `build-deb.sh` and PKGBUILD (`doc/examples`), Arch `.install` hint, RPM `%doc` | `50-laptux.rules` |
| Helper | `/usr/libexec/lenovo-control/lenovo-control-helper` | `bin/lenovo-control-helper`, Makefile `LIBEXECDIR`, `paths.py` `HELPER`, polkit `exec.path`, systemd unit, sleep hook, RPM `%files` | `/usr/libexec/laptux/laptux-helper` |
| Helper log prefix | `lenovo-control-helper: ` | `helper.py` `_log()`; **`privileged.explain_exit()` strips this exact prefix**, and `tests/test_helper.py` checks it | `laptux-helper: ` (change all three together) |
| Library dir | `/usr/lib/lenovo-control` | Makefile `LIBDIR`, RPM `%files` | `/usr/lib/laptux` |
| Data dir | `/usr/share/lenovo-control` (`po/` fallback) | Makefile `APPDATADIR`, RPM `%files` | `/usr/share/laptux` |
| UI config | `~/.config/lenovo-control/ui.json` | `prefs.py` | `~/.config/laptux/ui.json` |
| State | `/var/lib/lenovo-control/state.json` | `state.py`, `tests/test_helper.py`, systemd unit `ConditionPathExists`, sleep hook, `install.sh --purge`, deb `postrm` | `/var/lib/laptux/state.json` |
| Demo cache | `~/.cache/lenovo-control/demo/<profile>` | `demo.py` `cache_dir()` | `~/.cache/laptux/demo/<profile>` |
| systemd unit | `lenovo-control-restore.service` | `data/systemd/*.service.in`, Makefile, `install.sh`, deb `postinst`/`prerm`, Arch `.install`, RPM scriptlets, `bug_report.yml` (`journalctl -u`) | `laptux-restore.service` |
| Sleep hook | `/usr/lib/systemd/system-sleep/lenovo-control` | `data/systemd/lenovo-control.sleep.in`, Makefile, RPM `%files` | `.../system-sleep/laptux` |
| gettext domain | `lenovo-control` | `i18n.py` `DOMAIN`, Makefile (`.mo` names), `po/lenovo-control.pot`, `tools/extract_strings.py`, RPM `%files`, `docs/TRANSLATING.md` | `laptux` |
| Environment variables | none use a `LENOVO_CONTROL_` prefix. Demo mode is chosen with `--demo`, `--demo-profile` and `--demo-reset`. | — | `LAPTUX_SYSFS_ROOT` is new (SPEC §13) |
| Distribution package | `lenovo-control` | `build-deb.sh` (`Package`, file name), PKGBUILD (`pkgname`, `install=`), `packaging/arch/lenovo-control.install`, `packaging/rpm/lenovo-control.spec`, `ci.yml` (install step, artifact name), `release.yml` (tarball prefix) | `laptux` with `Provides`/`Replaces`/`Conflicts: lenovo-control` |
| GitHub repo metadata | description "...for Lenovo laptops on Linux. A community alternative to Lenovo Vantage."; 13 topics incl. `lenovo`, `lenovo-vantage`, `ideapad`, `legion`, `thinkpad`, `conservation-mode` | GitHub settings | updated after `gh repo rename` (Phase 1 checkpoint) |

Generated `.po` and `.pot` files contain about 330 hits each, nearly all of them `#: lenovo_control/...` source references. They are regenerated, not edited by hand.

### 4.2 Lenovo-specific code that keeps its name (moves to `laptux/vendors/lenovo/`)

- `device.py`: `DeviceInfo.is_lenovo`, `machine_type`, `series` (IdeaPad/Legion/LOQ/Yoga/ThinkPad/ThinkBook), `SERIES_LABELS`, and the Lenovo modules in `KNOWN_MODULES` (`ideapad_laptop`, `thinkpad_acpi`, `legion_laptop`, `lenovo_wmi_gamezone`, `lenovo_wmi_other`, `lenovo_ymc`).
- `features/battery.py`: `IdeapadConservationLegacy`, the `VPC2004:*` lookup `ideapad_attr()`, and the "Conservation mode" / "Rapid Charge" wording.
- `features/devices.py`: `FnLock`, `AlwaysOnUsb`, `CameraPower`, `TouchpadEC` and `FanMode` (all `ideapad_laptop`).
- `doctor.py`: Lenovo checks (driver not loaded, Rapid Charge kernel hint, LenovoLegionLinux hint).
- `demo.py`: IdeaPad, Legion and ThinkPad profiles with `LENOVO` DMI strings.
- `docs/HARDWARE.md`: the Lenovo token table, which becomes `docs/vendors/lenovo.md`.

### 4.3 Brand assets

- **Icon** `data/icons/hicolor/scalable/apps/io.github.lenovocontrol.LenovoControl.svg`: a laptop with a red screen and a battery with a charge-limit marker. There is no Lenovo logo or wordmark, but SPEC §7 asks for a new original icon (the penguin theme is optional) under the new App ID.
- **Screenshots** `docs/screenshots/*.png` (14 files) and `tour.gif` show "Lenovo Control" and Lenovo models. They are used by README, README.id.md and the metainfo, and need to be retaken after the rename.

## 5. Features and their SPEC §9 IDs

Backends are tried in the order listed. The first available one wins (`features/__init__.py`, `CANDIDATES`).

| Current ID | Backends (order) | Interface / driver | Root | Restored | SPEC ID | Goes to |
|---|---|---|---|---|---|---|
| `battery.charge_mode` | `ChargeTypes` → `IdeapadConservationLegacy` | `power_supply/BAT*/charge_types` (ideapad_laptop since Linux 6.17, `Fast` = Rapid Charge since 6.19; also Dell and others) → `VPC2004:*/conservation_mode` (ideapad_laptop, Linux 4.14+) | yes | yes | `battery.charge_mode` | generic + Lenovo (legacy backend, "Conservation mode" label) |
| `battery.thresholds` | `ChargeThresholds` | `power_supply/BAT*/charge_control_{start,end}_threshold`, also the older `charge_{start,stop}_threshold` names | yes | yes | `battery.charge_start_threshold` + `battery.charge_end_threshold` | generic |
| `battery.charge_behaviour` | `ChargeBehaviour` | `power_supply/BAT*/charge_behaviour` (e.g. thinkpad_acpi) | yes | no | `battery.charge_behaviour` | generic |
| `power.profile` | `PowerProfilesDaemon` → `PlatformProfile` | D-Bus `org.freedesktop.UPower.PowerProfiles` or `net.hadess.PowerProfiles` through `busctl` (no root) → `/sys/firmware/acpi/platform_profile` + `_choices` (ideapad_laptop DYTC, thinkpad_acpi, `lenovo-wmi-gamezone` adds `custom`/`max-power` on Legion/LOQ) | no / yes | no | `power.profile` | generic (the Legion extra modes come through `platform_profile`; no separate backend exists) |
| `gpu.mode` | `PrimeSelect` → `EnvyControl` | `prime-select query/<mode>`, `envycontrol --query/-s` | yes | no (needs reboot) | `gpu.mode` | generic |
| `input.fn_lock` | `FnLock` | `VPC2004:*/fn_lock` | yes | no | `keyboard.fn_lock` | Lenovo |
| `input.kbd_backlight` | `KbdBacklightUPower` → `KbdBacklightSysfs` | UPower `KbdBacklight` D-Bus (no root) → `/sys/class/leds/*::kbd_backlight` | no / yes | no | `keyboard.backlight` | generic |
| `input.touchpad` | `TouchpadEC` → `GnomeTouchpad` | `VPC2004:*/touchpad` (root) → gsettings `org.gnome.desktop.peripherals.touchpad send-events` (no root) | yes / no | no | `input.touchpad` | Lenovo (EC) + generic (gsettings) |
| `device.usb_charging` | `AlwaysOnUsb` | `VPC2004:*/usb_charging` | yes | yes | `usb.always_on` | Lenovo |
| `device.camera` | `CameraPower` | `VPC2004:*/camera_power` | yes | no | `camera.power` | Lenovo |
| `audio.mic_mute` | `MicMute` | `wpctl` (PipeWire) → `pactl` (PulseAudio) | no | no | `audio.mic_mute` | generic |
| `device.fan_mode` | `FanMode` | `VPC2004:*/fan_mode`, values 0/1/2/4 (firmware value 133 reads as 0) | yes | no | `fan.mode` | Lenovo |

Read-only functions that are not settings today:

| Function | Source | Proposed ID |
|---|---|---|
| Battery status, capacity, health, cycles, power, voltage, time left, adapter state (ignores `scope=Device` batteries such as mice) | `battery.py`, `summary.py` | `battery.status` (new, `readonly`) |
| GPU list with runtime PM state, read from sysfs without waking the GPU | `gpu.py` `list_gpus()` | `gpu.status` (new, `readonly`) |
| NVIDIA telemetry through `nvidia-smi`, only when the GPU is already awake | `gpu.py` `nvidia_telemetry()` | `gpu.telemetry` |
| Firmware updates through `fwupdmgr get-updates --json` (GUI System page only) | `gui/pages.py` | `firmware.updates` |
| Device and system info, driver checks, conflict checks (TLP, UPower "Preserve Battery Health", GNOME battery extensions, TLP with power-profiles-daemon, `pkexec`, helper, `acpi_call`) | `device.py`, `doctor.py` | Diagnostics page and `laptux report`; the conflict checks overlap PK-X02 |
| Temperature and fan speed | not implemented | `sensors.temperature`, `sensors.fan_speed` (new in v1, hwmon) |

Not present today: `keyboard.fn_win_swap`, `fan.boost` (both MSI, Phase 4).

### CLI (`lenovoctl`)

- **Commands:** `status [--json]`, `battery [--json]`, `info`, `list [--json]`, `get ID`, `set ID VALUE`, `doctor [--report]`.
- **Shortcuts:** `conservation`, `rapid`, `threshold`, `profile`/`mode`, `fnlock`, `usb`, `kbd`, `touchpad`, `camera`, `mic`, `fan`, `gpu`. Each prints the current value when given no argument. `conservation off` and `rapid off` only leave their own mode.
- **Global options:** `--version`, `--demo`, `--demo-profile NAME`, `--demo-reset`, `--lang CODE`, `--no-color` (also honours `NO_COLOR`).
- **Exit codes:** 0 OK, 1 nothing supported or a doctor warning, 2 usage error or doctor error, 3 invalid value, 4 not supported, 5 apply failed.
- The CLI imports no GTK, so it already meets SPEC §11.4 on that point. Missing for §11.4: a `report` command (today `doctor --report`, text only), `--json` for the report, and `report --capture`.

### GUI (`lenovo-control`)

- **Pages:** Dashboard, Battery, Performance (power mode and GPU mode with live GPU state and telemetry), Devices (keyboard, touchpad, power and ports, privacy, cooling), System (device and OS info, firmware updates), Settings.
- **Settings:** 9 themes (system, crimson, ocean, forest, sunset, midnight, nord, dracula, latte), a light/dark/system colour scheme, and 17 languages (en, id, zh_CN, hi, es, fr, ar, bn, pt, ru, ur, de, ja, tr, vi, ko, th; RTL for ar and ur), each with a complete translation. Also close to tray, start at login (XDG autostart, hidden in the tray) and a toggle for restoring settings at boot.
- **Tray:** a hand-written StatusNotifierItem + DBusMenu over Gio D-Bus, with the charging mode and power mode in its menu.
- **Demo profiles:** `ideapad-gaming-3` (default), `ideapad-legacy`, `legion-5`, `thinkpad-t14` and `generic` (an ASUS-like laptop with only a stop threshold). They are generated by `demo.py`; SPEC §11.5 turns them into fixtures.

## 6. Privileged helper and polkit against SPEC §10

The helper accepts `set <id> <value>`, `restore [--wait SECONDS]` and `set-restore on|off`. It runs as root through `pkexec`, or from the systemd unit and the sleep hook.

| SPEC §10 requirement | Today | Gap |
|---|---|---|
| Caller passes only a feature ID and a value | Yes. The ID must match `^[a-z_]+\.[a-z_]+$` and be in `FEATURE_IDS`. The value must match `^[A-Za-z0-9_.:,+-]{1,64}$`, so it cannot be a path. | — |
| Helper finds sysfs paths itself | Yes. Each feature class uses fixed paths and globs. | There is no `write_manifest` yet (Phase 2). |
| Reject paths whose `realpath` leaves `/sys` | No check. | Phase 2 |
| Enum values checked against hardware choices | Yes for `charge_types`, `charge_behaviour`, `platform_profile` and keyboard levels. `fan_mode` uses a fixed list (the driver publishes none), and `gpu.mode` uses each tool's fixed list. | Phase 2/3 must define how manifests describe enums the hardware does not list. |
| Thresholds: integers 0–100, start < end | End 1–100, start 0 to end−1. Writes are ordered because the kernel rejects start ≥ end. | Align the end range (SPEC allows 0). |
| Python in isolated mode (`-I`) | Yes, `#!/usr/bin/python3 -I`. | — |
| Plugins only from the installed root-owned directory | Not applicable yet. Code is loaded from `LIBDIR`, which `make install` writes. | Phase 2 |
| Ignore all environment variables, including `LAPTUX_SYSFS_ROOT` | The sysfs root cannot be set from the environment today. However, `commands.run()` copies `os.environ` into child processes, and `which()` searches `$PATH` first (`pkexec` and systemd do sanitise the environment). | Phase 2: absolute tool paths and a clean environment for children |
| No `shell=True` | Yes, none. | — |
| No EC writes, `acpi_call`, MSR/undervolt, or kernel module loading/building | Yes. `doctor` even reports `acpi_call` as unnecessary. | — |
| Polkit no looser than today | Action `io.github.lenovocontrol.helper`: `auth_admin` (any), `auth_admin` (inactive), `auth_admin_keep` (active), with an `exec.path` annotation. The optional rule returns YES only for local, active members of `sudo`, `wheel` or `admin`. | Keep these exact semantics under the new names. |
| A test for every rejection | Tests exist for: unknown or path-like ID, shell-like value, value not offered by the hardware, unsupported feature, user-level features refused (power-profiles-daemon, gsettings), and usage errors. | Missing: start ≥ end and out-of-range values through the helper, `realpath`, environment ignored. |

The helper refuses features that do not need root, so power-profiles-daemon and gsettings are never changed as root.

**Restore:** `lenovo-control-restore.service` runs `restore --wait 20` at boot when `state.json` exists. The system-sleep hook runs `restore --wait 5` in the background after resume. Only features that are both privileged and persistent are restored: `battery.charge_mode`, `battery.thresholds` and `device.usb_charging`. Features that are missing are skipped and logged, and one failure does not stop the others. `power.profile` through `platform_profile` is not restored, while power-profiles-daemon persists the profile itself.

## 7. Make targets

| Target | Before Phase 0 | After Phase 0 |
|---|---|---|
| `all` / `build` | compile `.po` → `build/locale/*/lenovo-control.mo` (skipped without `msgfmt`) | unchanged |
| `install`, `install-passwordless`, `uninstall` | install to `PREFIX`/`DESTDIR` | unchanged |
| `test` | `python3 -m unittest discover -s tests -t . -v` | uses the venv Python when present |
| `check` | `test` + `tools/extract_strings.py --check` | unchanged |
| `lint` | `ruff check .` + `shellcheck install.sh packaging/debian/build-deb.sh` | Ruff from the venv when present |
| `typecheck` | — | new: `mypy` (config in `pyproject.toml`) |
| `pot` | regenerate `po/lenovo-control.pot` | unchanged |
| `deb` | `packaging/debian/build-deb.sh` → `dist/lenovo-control_<ver>_all.deb` | builds from a copy in `~/.cache/laptux-build/src`, copies the `.deb` to `dist/` |
| `venv` | — | new: creates `~/.venvs/laptux` and installs `requirements-dev.txt` |
| `demo` | — (`./bin/lenovo-control --demo`) | new: `$(PYTHON) bin/lenovo-control --demo $(DEMO_ARGS)` |
| `clean` | remove `build`, `dist`, `__pycache__` | unchanged |

The old `make deb` also worked from `/mnt/c`, because `build-deb.sh` stages in `mktemp -d` under `/tmp`. The copy step is still required by SPEC §5, and it keeps `build/` out of the Windows checkout.

## 8. Minimum versions in the current repo

| Component | Minimum today | Source |
|---|---|---|
| Python | **3.9** | Ruff `target-version = "py39"` with UP006/UP007/UP035 ignored "to stay compatible with 3.9"; CI matrix 3.9, 3.11, 3.12, 3.13; deb `python3 (>= 3.9)`. SPEC §6 raises this to 3.11, and the 3.14 used in WSL is not in the CI matrix. |
| libadwaita | **1.4** | runtime check `MIN_ADW_MINOR = 4` (`gui/app.py`); deb `gir1.2-adw-1 (>= 1.4)`; RPM `libadwaita >= 1.4`; uses `Adw.SwitchRow`, `SpinRow`, `NavigationSplitView` and `Breakpoint` (1.4), and `Adw.AboutDialog` (1.5) with a fallback to `AboutWindow` |
| GTK | 4, no explicit minimum | follows libadwaita |
| PyGObject | no explicit minimum | — |
| System | polkit/`pkexec`, systemd (unit + system-sleep hook), `busctl` | packaging, `install.sh` |
| Optional | power-profiles-daemon or tuned-ppd, UPower, fwupd, nvidia-prime or envycontrol, `nvidia-smi`, `wpctl`/`pactl`, `gsettings`, an SNI tray host (AppIndicator extension on GNOME), Noto fonts | deb `Recommends`/`Suggests`, PKGBUILD `optdepends` |
| Dev tools | Ruff (unpinned in CI), ShellCheck, gettext, Xvfb + `dbus-run-session` for the GUI smoke test; mypy is new | `ci.yml`, Makefile |

## 9. Python in the target distributions (SPEC §4, §22)

Default `python3` checked live on 2026-12-03 (Launchpad, packages.debian.org, packages.fedoraproject.org and Bodhi, archlinux.org, the openSUSE Factory config and repo listing, distro mirrors and release pages).

| Distribution | Status today | `python3` |
|---|---|---|
| Ubuntu 24.04 LTS | supported | 3.12.3 |
| Ubuntu 26.04 LTS | supported | 3.14.3 |
| Debian 13 (trixie) | stable | 3.13.5 |
| Fedora 39 | **end of life since 2024-11-26** | 3.12 |
| Fedora 43 / 44 / 45 | 43 at or near end of life, 44 and 45 supported | 3.14.10 / 3.14.10 / 3.15.2 |
| openSUSE Tumbleweed | rolling (default `python313`) | 3.13.18 |
| Arch, Manjaro, CachyOS, EndeavourOS | rolling | 3.14.10 |
| Linux Mint 22.3 (Ubuntu 24.04 base) / LMDE 7 (Debian 13) | stable | 3.12.3 / 3.13.5 |
| Linux Mint 27 (Ubuntu 26.04 base) | beta | 3.14.3 |
| Pop!_OS 24.04 / 26.04 | both in use | 3.12.3 / 3.14.3 |
| AnduinOS 2.0.6 (Ubuntu 26.04) / 2.1.0 (Ubuntu 26.10) | released 2026-11-18 | 3.14.3 / 3.14.7 |

- **No target ships Python older than 3.11.** The oldest is 3.12.3 (Ubuntu 24.04 and the distributions built on it), so the SPEC §6 minimum of 3.11 is safe. Outside the target list, Ubuntu 22.04 still has 3.10 and Debian 12 has 3.11.
- **The oldest GTK stack** is Ubuntu 24.04: GTK 4.14.5, libadwaita **1.5.0**, PyGObject 3.48.2. Debian 13 has GTK 4.18.6, libadwaita 1.7.6 and PyGObject 3.50.0. The repo's libadwaita ≥ 1.4 floor stays valid.
- "Fedora 39+" in SPEC §4 is out of date. Fedora 39 is end of life, so the supported Fedora releases are 44 and 45.
- **Not verified:** `software.opensuse.org` blocked automated access, so the openSUSE row is based on the Factory config, the repo listing and Repology.

## 10. Tests

- **Framework:** stdlib `unittest`. `tests/helpers.FakeMachineTest` builds a demo profile into a temporary directory and points `sysfs` at it. The suite has no hardware or network access.
- **Modules:** `test_cli` (8 tests), `test_features` (20 tests: IdeaPad Gaming 3, legacy IdeaPad, ThinkPad, generic, peripheral batteries), `test_helper` (10 tests), `test_i18n` (6 tests).
- **GUI:** `tests/gui_smoke.py` is separate. It needs a display (`xvfb-run -a dbus-run-session`) and a fake tray host (`tests/fake_tray_host.py`), clicks through every page and the tray menu, and checks the simulated sysfs files.
- **Translations:** `tools/extract_strings.py --check` fails when any `.po` misses a string.

Baseline from Windows through `tools/wsl.ps1`, Python 3.14.4, source on `/mnt/c`:

| Command | Result |
|---|---|
| `make test` | **44 tests OK** in 0.6–1.3 s (about 8 s wall time including WSL start-up), well below the 60 s limit in SPEC §22 |
| `make check` | OK, 17 × 329/329 strings |
| `make lint` | Ruff: all checks passed. ShellCheck: not installed in WSL yet (CI runs it). |
| `make typecheck` | **8 errors** in 5 files, all `str | None` passed where `str` is expected: `sysfs.py:49`, `features/base.py:143`, `features/power.py:63`, `features/battery.py:135,272`, `features/devices.py:96,168,178`. Fixing them changes application code, so they were not touched in Phase 0. |
| `ruff format --check` | 24 of 55 files would be reformatted. The repo does not use the formatter today. |
| `make deb` | OK. No `.mo` files are included because `gettext` is missing in WSL (the app then reads the `.po` files). |
| GUI smoke test | not run: GTK 4 and libadwaita are not installed in WSL yet |

## 11. CI and release workflows

- **`ci.yml`** runs on pushes to `main`, on pull requests and on manual dispatch, on `ubuntu-24.04`. Jobs: Ruff + ShellCheck; unit tests and the translation check on Python 3.9/3.11/3.12/3.13; the GUI and tray smoke test under Xvfb with the distribution's GTK; and `make deb`, installed with `apt`, followed by `lenovoctl --version` and `lenovoctl --demo status`, with the `.deb` uploaded as an artifact.
- **`release.yml`** runs on `v*.*.*` tags. It checks that the tag matches `__version__`, runs the tests, builds the `.deb`, a `git archive` tarball and `SHA256SUMS`, extracts the notes from `CHANGELOG.md`, and runs `gh release create`.
- **`dependabot.yml`** updates GitHub Actions weekly.

Gaps against SPEC §15:

| Missing | Proposed phase |
|---|---|
| mypy job | Phase 1, after the 8 errors are fixed |
| CRLF check and a `100755` mode check for `bin/` and the helper | Phase 1 (the rename edits `ci.yml` anyway) |
| Build, install **and uninstall** the `.deb` in an Ubuntu 26.04 container (today: `ubuntu-24.04` runner, install only) | Phase 1 or 2 |
| Python 3.11 as the lowest version (drop 3.9, add 3.14) | Phase 1, together with the minimum bump |

The executable bits are correct in git today: `bin/*`, `install.sh` and `packaging/debian/build-deb.sh` are `100755`.

## 12. Name availability: `laptux`

Checked live on 2026-12-03.

| Where | Query | Result |
|---|---|---|
| AUR | RPC v5 search by `name` and `name-desc` | 0 results |
| Arch official repos | package search | 0 |
| Debian | packages.debian.org (binary and source names, all suites), sources.debian.org API, tracker, open WNPP bugs, NEW queue | no match, tracker 404 |
| Ubuntu | packages.ubuntu.com (binary and source names, all suites), Launchpad source package, project and PPA search | no match, 404 |
| Fedora | packages.fedoraproject.org (F43–F45, Rawhide, EPEL), dist-git `rpms/laptux`, COPR, Bugzilla package reviews | no match, 404 |
| openSUSE | Tumbleweed OSS repo listing, Repology | no match (the web search page blocked automated access) |
| PyPI | `pypi.org/pypi/laptux/json`, simple index | 404, so the name is free |
| Flathub | app ID `io.github.aangandhika.Laptux` (API and `flathub/` repo), search for "laptux" | 404, no match |
| Snap Store | `laptux` | 404 |
| GitHub | repositories named `laptux`, user/org `laptux`, `aangandhika/laptux` | none exist |
| Web | "laptux" | no Linux project or product of that name |

**Conclusion:** no distribution package uses `laptux`, so SPEC §7 does not require stopping. The domain `laptux.com` has been registered since 2008 and is parked (Sedo). The `.net`, `.org`, `.io`, `.dev` and `.app` domains show no registration record. Trademark databases were not checked.

## 13. MSI test laptop

Read on Windows with `Get-CimInstance` (no serial numbers recorded):

| Field | Value |
|---|---|
| Vendor (`sys_vendor`) | `Micro-Star International Co., Ltd.`, which matches SPEC §11.3 |
| Product | `Katana GF66 12UE`, version `REV:1.0`, family `GF`, SKU `1583.1` |
| Board | `MS-1583` `REV:1.0` |
| BIOS | `E1583IMS.112` (American Megatrends, 2025-09-08) |

`msi-ec` support. This is inferred, because the EC firmware can only be read on Linux:

- The driver matches the **EC firmware** string, not DMI. Two public EC dumps from MS-1583 laptops on the same BIOS `E1583IMS.112` show EC `1583EMS1.111` ([issue #404](https://github.com/MControlSuite/msi-ec/issues/404#issuecomment-3425821611), [#541](https://github.com/MControlSuite/msi-ec/issues/541)). Older BIOS versions pair with `1583EMS1.105` and `.110`.
- **Mainline** (`drivers/platform/x86/msi-ec.c`, first in Linux 6.4) lists only `1583EMS1.109` for this board, added in 7.2, and needs an exact match. It exposes only `charge_control_start_threshold` and `charge_control_end_threshold`. With `.111`, the mainline driver will most likely **not load** on this laptop.
- **DKMS** ([BeardOverflow/msi-ec](https://github.com/BeardOverflow/msi-ec), which now redirects to MControlSuite/msi-ec) lists `1583EMS1.1` in `ALLOWED_FW_G2_1`. Since PR #773 (2026-11-09) it ignores the last two characters, so any `1583EMS1.1xx` gets config **G2_1**. G2_1 offers charge control, webcam and webcam block, Fn/Win swap, cooler boost, shift modes (eco, comfort, turbo), super battery, fan modes (auto, silent, advanced), CPU/GPU temperature and fan speed, mic-mute and mute LEDs, and keyboard backlight levels 0–3. Discussion #277 lists "Katana GF66 12U(E/G) – 1583EMS1 – G2_1".
- **DKMS attributes** under `/sys/devices/platform/msi-ec/`: `webcam`, `webcam_block`, `fn_key`, `win_key`, `cooler_boost`, `shift_mode` + `available_shift_modes`, `fan_mode` + `available_fan_modes`, `super_battery`, `fw_version`, `fw_release_date`, and `cpu/` and `gpu/` with `realtime_temperature` and `realtime_fan_speed`. Outside that directory: the battery thresholds, `platform::micmute`, `platform::mute` and `msiacpi::kbd_backlight`. Laptux must never use the `debug=true` attributes (`ec_set` and others) or the `firmware=` override.
- **Checking on Linux:** `cat /sys/devices/platform/msi-ec/fw_version` (DKMS). On mainline, `dmesg` prints the unsupported version after `modprobe msi-ec`. From Windows, the BIOS setup screen (Main → System Information) may show the EC version, read-only.

Details go to `docs/hardware/msi.md` in Phase 4.

## 14. Risks

1. **The MSI laptop probably needs DKMS even for charge thresholds.** SPEC §2 promises thresholds on "msi-ec mainline", but mainline most likely does not cover EC `1583EMS1.111`. The owner's own MSI laptop then gets no stable MSI feature unless msi-ec DKMS is installed. With DKMS, the thresholds still appear in `power_supply`, where the generic backend treats them as `stable`.
2. **The DKMS sensors are not hwmon.** `msi-ec` reports CPU/GPU temperature and fan speed under `msi-ec/cpu|gpu/`, but SPEC §11.1 reads sensors from hwmon only.
3. **Raising Python to 3.11** touches CI, Ruff, mypy and every package's dependencies. The distribution check in §9 found nothing below 3.12, so the bump itself is safe.
4. **mypy baseline:** 8 errors must be fixed before "typecheck passes" can be required (§23). The fixes are small `None` guards in application code.
5. **Translation gate against SPEC §14.** `make check`, `test_i18n` and CI fail when any of the 16 non-English catalogs misses a string. SPEC §14 requires only Indonesian and lets other languages fall back to English, so every new string in Phases 2–5 would break CI. The check must be relaxed to "`id` complete, others may be partial".
6. **The rename has coupled pieces.** These must change together: the helper log prefix and `explain_exit`; the polkit action ID, the `exec.path` and the rules file; the state path in `state.py`, the unit `ConditionPathExists`, the sleep hook, `install.sh --purge` and deb `postrm`; and the unit name in Makefile, `install.sh`, deb scripts, the Arch `.install` file and RPM scriptlets.
7. **The old App ID is not ours.** `io.github.lenovocontrol` points at a GitHub account the maintainer does not own, so Flathub-style verification would never work. The new `io.github.aangandhika.Laptux` fixes this.
8. **The `.deb` root directory is mode `0700`.** `build-deb.sh` stages in `mktemp -d` and never runs `chmod 755` on it. dpkg tolerates this, but lint tools flag it. Fix while packaging is edited in Phase 1.
9. **Threshold split:** one combined feature (`START-STOP` syntax, ordered writes) becomes two IDs (SPEC §9). The CLI `threshold 75-80` shortcut and the ordering logic must survive.
10. **Fixed enum lists** (`fan_mode`, `gpu.mode`) conflict with "enum values validated against hardware choices" (§10). The manifests need a rule for drivers that publish no choice list.
11. **The WSL environment is incomplete until the maintainer runs `sudo apt install`.** Without it there is no GUI demo, GUI smoke test, ShellCheck or `.mo` build locally.
12. **No formatter:** adopting `ruff format` would reformat 24 files. Doing it inside the rename PR would bury real changes.
13. **The SPEC links `BeardOverflow/msi-ec`,** which now redirects to `MControlSuite/msi-ec`. PR #773 (prefix matching) is marked untested upstream, and `fan_mode=silent` can turn the fan off. Phase 4 should keep `fan.mode` experimental and warn about `silent`.
