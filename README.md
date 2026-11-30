<div align="center">

<img src="data/icons/hicolor/scalable/apps/io.github.lenovocontrol.LenovoControl.svg" width="112" alt="Lenovo Control icon">

# Lenovo Control

**Battery Conservation mode, Rapid Charge, power modes and device settings for Lenovo laptops on Linux.**<br>
A community-made, open-source alternative to the Windows-only Lenovo Vantage.

[![CI](https://github.com/aangandhika/lenovo-control/actions/workflows/ci.yml/badge.svg)](https://github.com/aangandhika/lenovo-control/actions/workflows/ci.yml)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776AB.svg?logo=python&logoColor=white)](#requirements)
[![GTK 4 + libadwaita](https://img.shields.io/badge/GTK%204-libadwaita-4A86CF.svg?logo=gnome&logoColor=white)](#requirements)
[![Languages: 17](https://img.shields.io/badge/languages-17-success.svg)](#translations)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

[Features](#features) ·
[Install](#installation) ·
[Usage](#usage) ·
[FAQ](#troubleshooting-and-faq) ·
[Contributing](CONTRIBUTING.md) ·
[Architecture](docs/ARCHITECTURE.md)

<img src="docs/screenshots/dashboard.png" width="820" alt="Lenovo Control dashboard on an IdeaPad Gaming 3">

</div>

> [!NOTE]
> Lenovo Control is not affiliated with, endorsed by, or sponsored by Lenovo. "Lenovo", "IdeaPad", "Legion", "ThinkPad", "Yoga", "LOQ" and "ThinkBook" are trademarks of Lenovo and are used here only to describe compatible hardware.

## Table of contents

- [Why Lenovo Control?](#why-lenovo-control)
- [Features](#features)
- [Hardware support](#hardware-support)
- [Screenshots](#screenshots)
- [Installation](#installation)
- [Usage](#usage)
- [Files and settings](#files-and-settings)
- [How it works](#how-it-works)
- [Security model](#security-model)
- [Troubleshooting and FAQ](#troubleshooting-and-faq)
- [Translations](#translations)
- [Contributing](#contributing)
- [Roadmap](#roadmap)
- [Acknowledgements](#acknowledgements)
- [License](#license)

## Why Lenovo Control?

Keeping a laptop plugged in all day while charging the battery to 100% wears the battery out faster and can make it swell. On Windows, Lenovo Vantage avoids this with **Conservation mode**. The battery stops charging at about 60–80% (depending on the model). From then on the laptop runs straight from the adapter while the battery rests, ready for a power cut.

You don't need Lenovo's software for this on Linux. The kernel's `ideapad_laptop` driver has controlled the same embedded controller since Linux 4.14, and newer kernels expose it through a standard interface. Lenovo Control puts a friendly GUI, a tray icon and a CLI on top of these interfaces. It also covers the rest of what people use Vantage for.

- **Safe by design.** It uses only mainline kernel interfaces and standard desktop services. There is no extra kernel module, no `acpi_call` and no hard-coded ACPI paths.
- **Auto-detecting.** A setting appears only when your laptop and kernel actually support it. Nothing is hard-coded per model.
- **Works without Lenovo hardware for development.** Every part, the GUI included, runs against simulated laptops.

## Features

| Feature | Works on | Linux interface | Needs root |
|---|---|---|:---:|
| **Conservation mode** | IdeaPad, IdeaPad Gaming, Legion, LOQ, Yoga, ThinkBook | `charge_types` = `Long_Life` (6.17+), or `VPC2004:*/conservation_mode` | ✔︎¹ |
| **Rapid Charge** | Models that report it | `charge_types` = `Fast` (6.19+) | ✔︎¹ |
| Start/stop charge thresholds | ThinkPad, ASUS, Framework and others | `charge_control_{start,end}_threshold` | ✔︎¹ |
| Pause charging / discharge on adapter | ThinkPad | `charge_behaviour` | ✔︎¹ |
| Battery health, capacity, cycle count, power draw | Any laptop | `/sys/class/power_supply` | — |
| Power mode (Quiet / Balanced / Performance, Fn+Q) | Most modern laptops | power-profiles-daemon / tuned-ppd, or `platform_profile` | — / ✔︎¹ |
| Fn Lock, Always-on USB, camera power, fan mode | IdeaPad family | `VPC2004:*` attributes | ✔︎¹ |
| Keyboard backlight | Any | UPower, or LED class | — / ✔︎¹ |
| Touchpad on/off | GNOME (X11 and Wayland) | gsettings | — |
| Microphone mute | Any | PipeWire (`wpctl`) / PulseAudio | — |
| Hybrid GPU status and NVIDIA telemetry | NVIDIA hybrid laptops | PCI runtime PM (never wakes the GPU) | — |
| GPU mode (hybrid / NVIDIA / integrated) | Ubuntu family, Arch, Fedora | `prime-select` or `envycontrol` | ✔︎¹ |
| Firmware update check | Models published on LVFS | fwupd | — |
| Diagnostics and conflict detection | Any | drivers, TLP, UPower, GNOME extensions | — |

¹ Through a small helper started with `pkexec`. You are asked for your password once every few minutes, or never with the [optional password-less rule](#security-model).

**Also included**

- **Tray icon.** Closing the window keeps the app running in the tray. Left-click the icon to bring the window back. The right-click menu shows the battery status and has Conservation mode, Rapid Charge, the power modes and **Quit**. Optionally the app starts hidden at login.
- **`lenovoctl` command-line tool**, with JSON output for scripts and status bars.
- **Re-apply after restart.** Battery settings are re-applied at boot and after suspend, as a safety net.
- **17 languages**, English by default. The language switches instantly, and right-to-left scripts are supported.
- **9 color themes** plus light/dark mode, and a responsive layout down to phone width.

## Hardware support

| Series | Kernel driver | What to expect |
|---|---|---|
| IdeaPad, IdeaPad Gaming, Yoga, ThinkBook, LOQ | `ideapad_laptop` | Conservation mode, Rapid Charge (if reported), power modes, Fn Lock, Always-on USB, keyboard backlight |
| Legion | `ideapad_laptop`, `lenovo-wmi-gamezone` | Same as above, plus extra power modes such as `custom` and `balanced-performance` |
| ThinkPad | `thinkpad_acpi` | Start/stop thresholds, charge behaviour, power modes, keyboard backlight |
| Other brands | generic power-supply class | Battery health, stop threshold where available, power modes |

**Kernel versions**

| Feature | Minimum Linux version |
|---|---|
| Conservation mode, legacy interface | 4.14 |
| Conservation mode via the standard `charge_types` interface | 6.17 |
| Rapid Charge | 6.19 |

Run `lenovoctl doctor` to see exactly what your machine supports.

> [!TIP]
> Hardware reports help a lot. Please share how it works on your model with the [hardware report form](https://github.com/aangandhika/lenovo-control/issues/new?template=hardware_report.yml).

## Screenshots

| Dashboard | Battery | Settings and themes |
|---|---|---|
| ![Dashboard](docs/screenshots/dashboard.png) | ![Battery page](docs/screenshots/battery.png) | ![Settings](docs/screenshots/settings.png) |

| Midnight theme | Indonesian, dark | Arabic (right-to-left) |
|---|---|---|
| ![Themes](docs/screenshots/themes.png) | ![Indonesian](docs/screenshots/dashboard-id.png) | ![Arabic](docs/screenshots/rtl-arabic.png) |

## Installation

### Requirements

- Linux with systemd and polkit
- Python 3.9 or newer
- For the GUI: GTK 4 and libadwaita 1.4 or newer, with PyGObject. That means Ubuntu 24.04+, Debian 13+, Fedora 39+, openSUSE Tumbleweed or current Arch. The command-line tool needs only Python.
- Optional: power-profiles-daemon or tuned-ppd, fwupd, `nvidia-prime` or `envycontrol`, Noto fonts for all scripts, and the AppIndicator extension on GNOME for the tray icon

### Quick install (any supported distribution)

```bash
git clone https://github.com/aangandhika/lenovo-control.git
cd lenovo-control
./install.sh
```

The script:

1. installs the dependencies with `apt`, `dnf`, `pacman` or `zypper`;
2. installs the app;
3. enables the restore service;
4. asks whether admin users may change settings without typing a password.

| Option | Effect |
|---|---|
| `--passwordless` / `--no-passwordless` | Answer the password-less question up front |
| `--cli-only` | Skip the GTK dependencies and install only `lenovoctl` |
| `--no-deps` | Don't touch the package manager |
| `--uninstall [--purge]` | Remove the app; `--purge` also deletes saved settings |

### Distribution packages

<details>
<summary><b>Debian, Ubuntu, Linux Mint, Pop!_OS, AnduinOS (.deb)</b></summary>

Download the `.deb` from the [latest release](https://github.com/aangandhika/lenovo-control/releases/latest), or build it yourself:

```bash
make deb
sudo apt install ./dist/lenovo-control_*_all.deb
```
</details>

<details>
<summary><b>Arch Linux, CachyOS, EndeavourOS, Manjaro</b></summary>

```bash
cd packaging/arch
makepkg -si
```
</details>

<details>
<summary><b>Fedora, openSUSE (RPM)</b></summary>

See [`packaging/rpm/lenovo-control.spec`](packaging/rpm/lenovo-control.spec):

```bash
git archive --prefix=lenovo-control-0.1.0/ -o ~/rpmbuild/SOURCES/lenovo-control-0.1.0.tar.gz HEAD
rpmbuild -bb packaging/rpm/lenovo-control.spec
```
</details>

<details>
<summary><b>Manual install with make</b></summary>

```bash
make
sudo make install                 # PREFIX=/usr/local and DESTDIR=... are supported
sudo systemctl enable lenovo-control-restore.service
sudo make install-passwordless    # optional
```
</details>

## Usage

### Desktop app

Open **Lenovo Control** from your app menu. The pages mirror Vantage:

| Page | What you can do |
|---|---|
| **My device** | Battery level and state at a glance, power mode buttons, GPU state, quick toggles |
| **Battery** | Charging mode (Standard / Conservation / Rapid) or thresholds, battery health, re-apply after restart |
| **Performance** | Power mode, GPU list with sleep state and telemetry, GPU mode |
| **Devices** | Fn Lock, keyboard backlight, touchpad, Always-on USB, camera, microphone, fan mode |
| **System** | Model, BIOS and EC versions, drivers, firmware updates, diagnostics with a copyable report |
| **Settings** | Theme, light/dark, language, close to tray, start at login |

Keyboard shortcuts: <kbd>F5</kbd> or <kbd>Ctrl</kbd>+<kbd>R</kbd> refreshes and <kbd>Ctrl</kbd>+<kbd>Q</kbd> quits.

### Command line

```bash
lenovoctl                          # overview: battery, health and every setting
lenovoctl conservation on          # keep the battery at ~60–80% while plugged in
lenovoctl rapid on                 # Rapid Charge (turns Conservation mode off)
lenovoctl profile quiet            # quiet | balanced | performance
lenovoctl threshold 75-80          # ThinkPad and others: start/stop thresholds
lenovoctl fnlock on
lenovoctl battery                  # health, capacity, cycles, power draw
lenovoctl list                     # every setting with its id and accepted values
lenovoctl set device.usb_charging on
lenovoctl doctor                   # drivers, kernel support and conflicts
lenovoctl doctor --report          # full report to attach to bug reports
lenovoctl status --json            # machine-readable output
```

The CLI uses the language chosen in the app (English by default). Override it per command with `--lang`, for example `--lang id` or `--lang ja`.

### Try it without the hardware

```bash
./bin/lenovo-control --demo                         # simulated IdeaPad Gaming 3
./bin/lenovo-control --demo-profile thinkpad-t14    # also: ideapad-legacy, legion-5, generic
./bin/lenovoctl --demo status
```

Demo mode never touches your real hardware.

## Files and settings

| Path | Contents | Written by |
|---|---|---|
| `~/.config/lenovo-control/ui.json` | Theme, language, close-to-tray, last page | the app (your user) |
| `~/.config/autostart/io.github.lenovocontrol.LenovoControl.desktop` | Start at login | the app (your user) |
| `/var/lib/lenovo-control/state.json` | Battery settings to re-apply at boot/resume | the helper (root) |
| `/etc/polkit-1/rules.d/50-lenovo-control.rules` | Optional password-less rule | the installer |
| `/usr/libexec/lenovo-control/lenovo-control-helper` | Privileged helper | the package |

## How it works

```
GUI (GTK 4) ─┐                 ┌─ sysfs (ideapad_laptop, thinkpad_acpi, power_supply, platform_profile)
CLI ─────────┼─ feature registry ─┼─ D-Bus (power-profiles-daemon, UPower)        ← as your user
Tray (D-Bus) ┘   picks a backend  └─ tools (gsettings, wpctl, prime-select, fwupd)
                          │
                          └── privileged writes → pkexec → lenovo-control-helper (root, validated)
```

Each setting is a *feature* with one or more *backends*. The registry picks the first backend that works on your machine. Read [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the full picture and [docs/HARDWARE.md](docs/HARDWARE.md) for every kernel interface used.

## Security model

- Settings that only need your user account are changed directly as you. These are the power mode (via power-profiles-daemon), the keyboard backlight (UPower), the touchpad and the microphone.
- Everything else goes through `lenovo-control-helper`, started with `pkexec`. The helper:
  - accepts only `set <known-setting> <value>`, `restore` and `set-restore on|off`;
  - never takes file paths from the caller;
  - checks every value against what the hardware advertises;
  - refuses user-level settings, so nothing runs as root that shouldn't.
- The optional rule (`./install.sh --passwordless`) lets members of `sudo`, `wheel` or `admin` skip the password, but only while they are logged in locally and their session is active.

See [SECURITY.md](SECURITY.md) to report a vulnerability.

## Troubleshooting and FAQ

Start with `lenovoctl doctor`. It checks drivers, kernel support and conflicting tools.

<details>
<summary><b>"No battery charge control found"</b></summary>

Check that the driver is loaded with `lsmod | grep ideapad` (or `thinkpad`). If it isn't, try `sudo modprobe ideapad_laptop`. A few budget models don't expose Conservation mode to Linux at all.
</details>

<details>
<summary><b>Rapid Charge is missing</b></summary>

It needs Linux 6.19 or newer (check with `uname -r`), and it only appears if your firmware reports support for it.
</details>

<details>
<summary><b>Conservation mode turns itself off</b></summary>

Another tool is managing charging too. It is usually one of these:

- TLP, with `START/STOP_CHARGE_THRESH_BAT0`
- a GNOME battery extension
- GNOME Settings → Power → "Preserve Battery Health"

Keep only one of them; `lenovoctl doctor` reports these.
</details>

<details>
<summary><b>The battery stays at 100% after turning Conservation mode on</b></summary>

That's expected. Conservation mode stops charging; it does not drain the battery. Use the laptop on battery until it drops below the limit.
</details>

<details>
<summary><b>No tray icon, or closing the window quits the app</b></summary>

Your desktop has no tray. Ubuntu and its derivatives ship the AppIndicator extension. On stock GNOME, install and enable "AppIndicator and KStatusNotifierItem Support". KDE Plasma, Cinnamon, XFCE and Budgie work out of the box. Without a tray, closing the window quits the app on purpose, so it can never get stuck invisible.
</details>

<details>
<summary><b>Some languages show boxes instead of letters</b></summary>

Install the Noto fonts:

- Debian/Ubuntu: `sudo apt install fonts-noto-core fonts-noto-cjk`
- Fedora: `sudo dnf install google-noto-sans-fonts google-noto-sans-cjk-fonts`
- Arch: `sudo pacman -S noto-fonts noto-fonts-cjk`
</details>

<details>
<summary><b>Power mode keeps changing back</b></summary>

TLP and power-profiles-daemon are probably both running and overriding each other. Keep only one of them.
</details>

<details>
<summary><b>Does it work on Wayland?</b></summary>

Yes. Nothing depends on X11. The touchpad toggle uses GNOME's settings and the tray uses D-Bus.
</details>

<details>
<summary><b>Can it change fan curves or power limits on Legion?</b></summary>

Not yet. Use [LenovoLegionLinux](https://github.com/johnfanv2/LenovoLegionLinux) for now, and see the [roadmap](#roadmap).
</details>

## Translations

English is the default. Pick a language under **Settings → Language** and the app switches instantly.

| Language | Code | Status |
|---|---|---|
| English | `en` | Source language |
| Bahasa Indonesia | `id` | Complete |
| 中文（简体）Chinese (Simplified) | `zh_CN` | Complete, needs native review |
| हिन्दी Hindi | `hi` | Complete, needs native review |
| Español Spanish | `es` | Complete, needs native review |
| Français French | `fr` | Complete, needs native review |
| العربية Arabic (RTL) | `ar` | Complete, needs native review |
| বাংলা Bengali | `bn` | Complete, needs native review |
| Português Portuguese | `pt` | Complete, needs native review |
| Русский Russian | `ru` | Complete, needs native review |
| اردو Urdu (RTL) | `ur` | Complete, needs native review |
| Deutsch German | `de` | Complete, needs native review |
| 日本語 Japanese | `ja` | Complete, needs native review |
| Türkçe Turkish | `tr` | Complete, needs native review |
| Tiếng Việt Vietnamese | `vi` | Complete, needs native review |
| 한국어 Korean | `ko` | Complete, needs native review |
| ไทย Thai | `th` | Complete, needs native review |

Native speakers are very welcome to review and improve these. See [docs/TRANSLATING.md](docs/TRANSLATING.md). A short [Indonesian README](README.id.md) is also available.

## Contributing

Contributions of every size are welcome: bug reports, hardware reports, translations, docs and code. You don't need a Lenovo laptop, because demo mode simulates five different machines.

```bash
git clone https://github.com/aangandhika/lenovo-control.git && cd lenovo-control
make test                         # unit tests, no hardware needed
./bin/lenovo-control --demo       # run the GUI from source
```

Please read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request, and follow our [Code of Conduct](CODE_OF_CONDUCT.md). For questions, see [SUPPORT.md](SUPPORT.md).

## Roadmap

- [ ] Backend for the mainline `lenovo-wmi-other` firmware-attributes interface: Legion/LOQ power limits and fan control
- [ ] Notifications when battery health drops
- [ ] Flathub or another sandboxed package. This is hard because the app needs host sysfs and pkexec.
- [ ] More real-hardware test reports, collected in a compatibility list
- [ ] Native-speaker review of all translations

Have an idea? [Open a feature request](https://github.com/aangandhika/lenovo-control/issues/new?template=feature_request.yml).

## Acknowledgements

- The Linux kernel developers of `ideapad_laptop`, `thinkpad_acpi`, the power-supply class and `platform_profile`, who made all of this possible with stable, documented interfaces.
- [power-profiles-daemon](https://gitlab.freedesktop.org/upower/power-profiles-daemon), [UPower](https://gitlab.freedesktop.org/upower/upower) and [fwupd](https://github.com/fwupd/fwupd).
- [LenovoLegionLinux](https://github.com/johnfanv2/LenovoLegionLinux) for pioneering Legion support on Linux.
- Earlier community scripts that inspired the feature list: [niizam/vantage](https://github.com/niizam/vantage) and [yashbhangale/lenovo-vantage-features-for-linux](https://github.com/yashbhangale/lenovo-vantage-features-for-linux).

## License

Lenovo Control is free software, licensed under the [GNU General Public License v3.0 or later](LICENSE).
