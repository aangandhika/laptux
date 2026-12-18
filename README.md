<div align="center">

<img src="data/icons/hicolor/scalable/apps/io.github.aangandhika.Laptux.svg" width="112" alt="Laptux icon">

# Laptux

### All-in-One Laptop Control Center for Linux.

**Battery care, power modes and every device switch in one app.** Laptux is the open-source, Linux-native answer to the Windows apps that laptop makers ship: Acer PredatorSense and NitroSense, ASUS Armoury Crate and MyASUS, Alienware Command Center, GIGABYTE Control Center, HONOR PC Manager, HP OMEN Gaming Hub, Huawei PC Manager, Lenovo Vantage, MSI Center and Samsung Settings. It is built on the kernel's own interfaces, covers Framework laptops too, and more brands are on the way.

**Plugged in all day, full when you leave:** Conservation mode keeps the battery at a healthy level, about 60%, while you work on the charger, and Laptux lets it charge to 100% while the laptop is shut down.

[![CI](https://github.com/aangandhika/laptux/actions/workflows/ci.yml/badge.svg)](https://github.com/aangandhika/laptux/actions/workflows/ci.yml)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB.svg?logo=python&logoColor=white)](#requirements)
[![GTK 4 + libadwaita](https://img.shields.io/badge/GTK%204-libadwaita-4A86CF.svg?logo=gnome&logoColor=white)](#requirements)
[![Languages: 17](https://img.shields.io/badge/languages-17-success.svg)](#translations)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

[Highlights](#highlights) ·
[Features](#features) ·
[Install](#installation) ·
[Usage](#usage) ·
[FAQ](#troubleshooting-and-faq) ·
[Contributing](CONTRIBUTING.md) ·
[Architecture](docs/ARCHITECTURE.md)

<img src="docs/screenshots/tour.gif" width="860" alt="A tour of Laptux: the dashboard, battery, performance, devices, system and settings pages, then several color themes, a Legion laptop and an MSI laptop">

<sub>Every page, three themes and dark mode. Recorded in demo mode on a simulated IdeaPad Gaming 3, see <a href="#screenshots">more screenshots</a>.</sub>

</div>

> [!NOTE]
> Laptux is an independent project and is not affiliated with, endorsed by, or sponsored by Lenovo, Micro-Star International (MSI), or any other laptop manufacturer. All trademarks belong to their respective owners. Names such as "Lenovo", "IdeaPad", "Legion", "ThinkPad", "Yoga", "LOQ" and "ThinkBook" are used here only to describe compatible hardware.

## Highlights

<table>
  <tr>
    <td colspan="2" valign="top">
      <h3>🔋 Plugged in all day, full when you leave</h3>
      A laptop that sits on the charger at 100% all day wears its battery out. Turn on <b>Conservation mode</b> once: whenever the charger is in, the battery stops at about 60% (up to 80% on some models) and the laptop runs straight from the adapter. You can leave it plugged in every day without worrying about the battery.<br><br>
      Every laptop charges to 100% while it is off, but only when nothing limits the charge. Conservation mode keeps limiting it even then, so on Windows you have to turn it off before you shut down and on again afterwards. Turn on <b>Charge to full while off</b> and Laptux does both for you. At shut down it lifts the limit, and the battery charges to 100% while the laptop is off. At the next start, Conservation mode is back on by itself.<br><br>
      <b>The result:</b> a battery that lasts for years at the desk, and a full one when you pick up the laptop and go. You never have to touch a setting.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🚀 Power modes at a click</h3>
      Quiet, Balanced and Performance, the same as <kbd>Fn</kbd>+<kbd>Q</kbd>, from the app, the tray or the terminal. Brand modes are included where the laptop has them: Extreme Mode, G-Mode, Acer Turbo and MSI shift modes.
    </td>
    <td width="50%" valign="top">
      <h3>🎮 Know what your GPU is doing</h3>
      See at a glance whether the NVIDIA GPU sleeps or is awake and drawing power. Checking never wakes it, and live telemetry shows while it runs. Switch between hybrid, NVIDIA and integrated mode.
    </td>
  </tr>
  <tr>
    <td valign="top">
      <h3>⌨️ Every device switch in one place</h3>
      Fn Lock, keyboard backlight, touchpad, Always-on USB, the camera switch and microphone mute, without hunting through settings or hotkeys.
    </td>
    <td valign="top">
      <h3>🌡️ Temperatures and fans</h3>
      Temperatures and fan speeds, fan boost and maximum fan speed, and fan curves that the firmware runs on ASUS ROG and TUF.
    </td>
  </tr>
  <tr>
    <td valign="top">
      <h3>🛡️ Safe by design</h3>
      It uses only mainline kernel interfaces and standard desktop services: no extra kernel module, no raw embedded-controller writes and no <code>acpi_call</code>. A small helper does the root work and accepts only known settings with values the hardware advertises.
    </td>
    <td valign="top">
      <h3>🩺 Finds what's wrong</h3>
      <code>laptux doctor</code> checks drivers and kernel support. It also names the tools that fight over the same settings, such as TLP, auto-cpufreq, TuneD or a GNOME battery extension, and says how to fix it.
    </td>
  </tr>
  <tr>
    <td valign="top">
      <h3>🧰 App, tray and command line</h3>
      A native GTK 4 and libadwaita app, a tray menu for quick changes, and <code>laptux</code> with JSON output for scripts and status bars. 17 languages and 9 color themes.
    </td>
    <td valign="top">
      <h3>✅ Tested, not guessed</h3>
      Every change is tested against 26 simulated laptops, one of them recorded from real hardware. The IdeaPad Gaming 3 15ACH6 is <a href="docs/hardware/lenovo.md">verified on the laptop itself</a>. A setting appears only when your laptop and kernel really support it.
    </td>
  </tr>
</table>

## Table of contents

- [Highlights](#highlights)
- [Why Laptux?](#why-laptux)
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

## Why Laptux?

Most laptop makers ship a Windows app for the settings their firmware keeps: battery charge limits, power modes, fans, Fn Lock, the keyboard backlight and more. None of them runs on Linux.

| Brand | The Windows app Laptux stands in for |
|---|---|
| Acer | PredatorSense, NitroSense |
| ASUS | Armoury Crate, MyASUS |
| Dell | Alienware Command Center, Dell Power Manager |
| Framework | none: the BIOS setup and `framework_tool` |
| GIGABYTE | GIGABYTE Control Center |
| HONOR | PC Manager |
| HP | OMEN Gaming Hub |
| Huawei | PC Manager |
| Lenovo | Lenovo Vantage |
| MSI | MSI Center |
| Samsung | Samsung Settings |

Take battery care. Keeping a laptop plugged in all day while charging the battery to 100% wears the battery out faster and can make it swell. The vendor apps stop charging at a healthy level instead: Lenovo calls it **Conservation mode**, MSI **Battery Master** and ASUS **Battery Health Charging**. From then on the laptop runs straight from the adapter while the battery rests, ready for a power cut.

You don't need the vendor's software for this on Linux. The kernel's own drivers reach the same embedded controller and firmware settings, and newer kernels expose them through standard interfaces. Laptux puts a friendly GUI, a tray icon and a CLI on top of these interfaces, for each brand in [Hardware support](#hardware-support).

- **Safe by design.** It uses only mainline kernel interfaces and standard desktop services. There is no extra kernel module, no `acpi_call` and no hard-coded ACPI paths.
- **Auto-detecting.** A setting appears only when your laptop and kernel actually support it. Nothing is hard-coded per model.
- **Works without Lenovo hardware for development.** Every part, the GUI included, runs against simulated laptops.

## Features

| Feature | Works on | Linux interface | Needs root |
|---|---|---|:---:|
| **Conservation mode** | IdeaPad, IdeaPad Gaming, Legion, LOQ, Yoga, ThinkBook | `charge_types` = `Long_Life` (6.17+), or `VPC2004:*/conservation_mode` | ✔︎¹ |
| **Rapid Charge** | Models that report it | `charge_types` = `Fast` (6.19+) | ✔︎¹ |
| **Charge to full while off** | Laptops with a charging mode such as Conservation mode | the charging mode is lifted at power off and set again at the next start (systemd) | ✔︎¹ |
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
| BIOS settings, read-only | ThinkPad, Dell and HP business models, Galaxy Book, ASUS, coreboot | `/sys/class/firmware-attributes` | —² |
| Fan curves run by the firmware | ASUS ROG and TUF | asusd, or `asus-wmi` (`asus_custom_fan_curve`) | — / ✔︎¹ |
| Diagnostics and conflict detection | Any | drivers; TLP, auto-cpufreq, TuneD, system76-power, asusd, supergfxd, Div Acer Manager Max, GNOME extensions, UPower | — |

¹ Through a small helper started with `pkexec`. You are asked for your password once every few minutes, or never with the [optional password-less rule](#security-model).
² ThinkPad and Dell firmware let only root read the values: `sudo laptux bios` shows them.

**Also included**

- **Tray icon.** Closing the window keeps the app running in the tray. Left-click the icon to bring the window back. The right-click menu shows the battery status and has Conservation mode, Rapid Charge, the power modes and **Quit**. Optionally the app starts hidden at login.
- **`laptux` command-line tool**, with JSON output for scripts and status bars.
- **Re-apply after restart.** Battery settings are re-applied at boot and after suspend, as a safety net.
- **Charge to full while off.** Off by default. Turning it on first shows a warning that explains what it does and what it costs. Only a shut down counts: a restart or sleep keeps the limit. [How it works](docs/vendors/generic.md#charge-to-full-while-off).
- **17 languages**, English by default. The language switches instantly, and right-to-left scripts are supported.
- **9 color themes** plus light/dark mode, and a responsive layout down to phone width.

## Hardware support

| Brand | Series | Kernel driver | What to expect | Support |
|---|---|---|---|---|
| [Lenovo](docs/vendors/lenovo.md) | IdeaPad, IdeaPad Gaming, Yoga, ThinkBook, LOQ | `ideapad_laptop` | Conservation mode, Rapid Charge (if reported), power modes, Fn Lock, Always-on USB, keyboard backlight | **verified**: IdeaPad Gaming 3 15ACH6; other models unverified |
| [Lenovo](docs/vendors/lenovo.md) | Legion | `ideapad_laptop`, `lenovo-wmi-gamezone` | Same as above, plus `max-power` (Extreme Mode) on models that have it | unverified |
| [Lenovo](docs/vendors/lenovo.md) | ThinkPad | `thinkpad_acpi` | Start/stop thresholds, charge behaviour, power modes, keyboard backlight | unverified |
| [MSI](docs/vendors/msi.md) | laptops whose EC firmware the driver knows | `msi-ec` (official kernel) | Charge limit | unverified |
| [MSI](docs/vendors/msi.md) | laptops whose EC firmware the driver knows | `msi-ec` DKMS (out-of-tree) | Charge limit and keyboard backlight; after you turn them on in Settings: shift modes (Eco, Comfort, Sport, Turbo), fan modes, Cooler Boost, webcam, Fn/Windows key swap | unverified; the extra settings are **experimental** |
| [Samsung](docs/vendors/samsung.md) | Galaxy Book2 and newer | `samsung-galaxybook` (Linux 6.15+) | Power modes (Silent, Quiet, Optimized, High performance), charge limit, keyboard backlight, USB charging while off, power on when the lid opens, blocking the camera and microphone | unverified |
| [Huawei, HONOR](docs/vendors/huawei.md) | MateBook, MagicBook | `huawei-wmi` (Linux 5.5+) | Start/stop charge thresholds, Fn Lock (newer models: Linux 7.3+) | unverified |
| [Framework](docs/vendors/framework.md) | Laptop 12, 13, 16 | ChromeOS EC (`cros_charge-control`, `cros_ec_hwmon`; Linux 6.11+) | Start/stop thresholds and charge behaviour where the EC offers the standard interface (otherwise the charge limit stays in the BIOS setup), keyboard backlight, EC temperatures and fans | unverified |
| [HP](docs/vendors/hp.md) | OMEN, Victus; EliteBook, ProBook, ZBook | `hp-wmi`; `hp-bioscfg` | Power modes per board (cool, quiet, low-power, balanced, performance), fan speeds; **experimental**: maximum fan speed. Business models: BIOS settings, read-only | unverified |
| [Dell](docs/vendors/dell.md) | Alienware, Dell G; Latitude, Precision | `alienware-wmi` (Linux 6.16+), `dell-laptop`; `dell-wmi-sysman` | Power modes with G-Mode, temperatures and fans, CPU and GPU fan boost; charging modes and thresholds where the firmware offers them. Business models: BIOS settings, read-only | unverified |
| [Acer](docs/vendors/acer.md) | Predator, Nitro | `acer-wmi`, `acer-wmi-battery` (Linux 7.4) | Power modes with Acer's names (Eco to Turbo), temperatures and fans, maximum fan speed (Linux 6.19+), the 80% battery health mode; **experimental**: Linuwu-Sense battery limiter and fan speed | unverified |
| [ASUS](docs/vendors/asus.md) | ROG, TUF, Zenbook, Vivobook | asusd and supergfxd over D-Bus when they run, else `asus-wmi` | Charge limit, power modes, fan curves and GPU mode through asusd and supergfxd; without them charge limit, power modes, keyboard backlight, fans and fan curves. Everything else stays with asusctl | unverified; a Vivobook 16 V3607VU [shows its readings](docs/hardware/asus.md), changes not checked yet |
| [Gigabyte](docs/vendors/gigabyte.md) | AERO, AORUS | none in the official kernel; gigabyte-laptop-wmi (out of tree) | Temperatures and fans; **experimental**: charge limit and fan mode | unverified |
| [Any brand](docs/vendors/generic.md) | | standard kernel interfaces | Battery health, charge thresholds or modes where the driver offers them, power modes, keyboard backlight, temperatures and fans | depends on the driver |

What the support levels mean:

- **verified:** tested on a real laptop, with a report in [docs/hardware/](docs/hardware/README.md). So far the IdeaPad Gaming 3 15ACH6; the maintainer's Katana GF66 is next, before the first release.
- **unverified:** built from the kernel documentation and the driver code, and tested on simulated laptops only. Your [hardware report](https://github.com/aangandhika/laptux/issues/new?template=hardware_report.yml) can change that.
- **experimental:** uses a driver that is not part of the official kernel; see below.

More cross-cutting features are planned as work packages in the [roadmap](docs/roadmap/README.md). Missing your laptop? Send a [device support request](https://github.com/aangandhika/laptux/issues/new?template=device_support.yml).

**Experimental features** use drivers that are not part of the official kernel, such as msi-ec DKMS. They stay hidden until you turn them on in Settings → Advanced (or add `--experimental` to a CLI command), carry an "Experimental" badge, and are never re-applied at boot.

**Kernel versions**

| Feature | Minimum Linux version |
|---|---|
| Conservation mode, legacy interface | 4.14 |
| Conservation mode via the standard `charge_types` interface | 6.17 |
| Rapid Charge | 6.19 |
| MSI charge limit (`msi-ec`) | 6.4 |
| Samsung Galaxy Book (`samsung-galaxybook`) | 6.15 |
| Huawei and HONOR thresholds and Fn Lock (`huawei-wmi`) | 5.5 (Fn Lock on newer models: 7.3) |
| Framework charge control and EC sensors (`cros_charge-control`, `cros_ec_hwmon`) | 6.11 |

Run `laptux doctor` to see exactly what your machine supports.

> [!TIP]
> Hardware reports help a lot. Please share how it works on your model with the [hardware report form](https://github.com/aangandhika/laptux/issues/new?template=hardware_report.yml).

## Screenshots

All screenshots come from the real app running in [demo mode](#try-it-without-the-hardware), which simulates the hardware. Click any image to see it at full size.

### Light and dark

Follows the GNOME light/dark setting, or pick one yourself.

<p align="center">
  <img src="docs/screenshots/light-dark.png" width="900" alt="The dashboard side by side in light and dark mode">
</p>

### Every page

<table>
  <tr>
    <th width="50%">My device</th>
    <th width="50%">Battery</th>
  </tr>
  <tr>
    <td><img src="docs/screenshots/dashboard.png" alt="My device: battery level, power mode, GPU state and quick settings"></td>
    <td><img src="docs/screenshots/battery.png" alt="Battery: charging mode and battery health"></td>
  </tr>
  <tr>
    <td>Battery state, power mode, GPU state and quick toggles at a glance.</td>
    <td>Standard, Conservation and Rapid Charge, plus health, capacity and cycle count.</td>
  </tr>
  <tr>
    <th>Performance</th>
    <th>Devices</th>
  </tr>
  <tr>
    <td><img src="docs/screenshots/performance.png" alt="Performance: power modes, graphics cards and GPU mode"></td>
    <td><img src="docs/screenshots/devices.png" alt="Devices: Fn Lock, keyboard backlight, touchpad, Always-on USB and microphone"></td>
  </tr>
  <tr>
    <td>Power modes (the same as <kbd>Fn</kbd>+<kbd>Q</kbd>), GPU sleep state and hybrid/NVIDIA mode.</td>
    <td>Fn Lock, keyboard backlight, touchpad, Always-on USB and microphone mute.</td>
  </tr>
  <tr>
    <th>System</th>
    <th>Settings</th>
  </tr>
  <tr>
    <td><img src="docs/screenshots/system.png" alt="System: model, machine type, BIOS and EC firmware, operating system and kernel"></td>
    <td><img src="docs/screenshots/settings.png" alt="Settings: theme, light/dark, language and background options"></td>
  </tr>
  <tr>
    <td>Model, BIOS and EC versions, drivers, firmware updates and a copyable diagnostics report.</td>
    <td>Theme, light/dark, language, close to tray and start at login.</td>
  </tr>
</table>

### One app, many laptops

Laptux looks at what your kernel exposes and shows only the controls your laptop really has.

<table>
  <tr>
    <th width="50%">Legion 5: extra power modes</th>
    <th width="50%">ThinkPad T14: start/stop charge thresholds</th>
  </tr>
  <tr>
    <td><img src="docs/screenshots/legion-5.png" alt="Legion 5 in dark mode with four power modes, including Maximum power"></td>
    <td><img src="docs/screenshots/thinkpad-t14.png" alt="ThinkPad T14 battery page with start and stop charge thresholds and presets"></td>
  </tr>
  <tr>
    <th>Older IdeaPad on an older kernel</th>
    <th>MSI Katana with msi-ec DKMS: experimental settings</th>
  </tr>
  <tr>
    <td><img src="docs/screenshots/ideapad-legacy.png" alt="IdeaPad 5 14ALC05 on Ubuntu 22.04 using the legacy conservation mode interface"></td>
    <td><img src="docs/screenshots/msi-dkms.png" alt="MSI Katana GF66 12UE devices page: Fn and Windows keys, camera, fan mode and Cooler Boost, each with an Experimental badge"></td>
  </tr>
  <tr>
    <td colspan="2" align="center">Your laptop? Run <code>laptux doctor</code> and share the result in a <a href="https://github.com/aangandhika/laptux/issues/new?template=hardware_report.yml"><b>hardware report</b></a>. Every report helps other owners of the same model.</td>
  </tr>
</table>

### 9 color themes

<p align="center">
  <img src="docs/screenshots/themes-grid.png" width="900" alt="The dashboard in all nine themes: System, Crimson, Ocean, Forest, Sunset, Latte, Midnight, Nord and Dracula">
</p>

### 17 languages

English by default, switchable instantly. Arabic and Urdu use a right-to-left layout.

<p align="center">
  <img src="docs/screenshots/languages-grid.png" width="900" alt="The dashboard in English, Indonesian, Chinese, Hindi, Spanish, Arabic, Japanese, Russian and Thai">
</p>

### Command line

Everything in the app is also available from `laptux`, with JSON output for scripts.

<p align="center">
  <img src="docs/screenshots/cli.png" width="760" alt="Terminal showing laptux status, then turning Conservation mode off and switching to Performance mode">
</p>

## Installation

### Requirements

- Linux with systemd and polkit
- Python 3.11 or newer
- For the GUI: GTK 4 and libadwaita 1.4 or newer, with PyGObject. That means Ubuntu 24.04+, Debian 13+, a supported Fedora release, openSUSE Tumbleweed or current Arch. The command-line tool needs only Python.
- Optional: power-profiles-daemon or tuned-ppd, fwupd, `nvidia-prime` or `envycontrol`, Noto fonts for all scripts, and the AppIndicator extension on GNOME for the tray icon

### Quick install (any supported distribution)

```bash
git clone https://github.com/aangandhika/laptux.git
cd laptux
./install.sh
```

The script:

1. installs the dependencies with `apt`, `dnf`, `pacman` or `zypper`;
2. installs the app;
3. enables the restore and shut-down services;
4. asks whether admin users may change settings without typing a password.

| Option | Effect |
|---|---|
| `--passwordless` / `--no-passwordless` | Answer the password-less question up front |
| `--cli-only` | Skip the GTK dependencies and install only `laptux` |
| `--no-deps` | Don't touch the package manager |
| `--uninstall [--purge]` | Remove the app; `--purge` also deletes saved settings |

### Distribution packages

Every change is built, installed and removed again in clean containers: the `.deb` on Ubuntu 26.04, the `.rpm` on Fedora 45 and the Arch package on Arch Linux. Each release carries all three, with the source tarball and checksums.

<details>
<summary><b>Debian, Ubuntu, Linux Mint, Pop!_OS, AnduinOS (.deb)</b></summary>

Download the `.deb` from the [latest release](https://github.com/aangandhika/laptux/releases/latest), or build it yourself:

```bash
make deb
sudo apt install ./dist/laptux_*_all.deb
```
</details>

<details>
<summary><b>Fedora (.rpm)</b></summary>

Download the `.rpm` from the [latest release](https://github.com/aangandhika/laptux/releases/latest), or build it yourself (needs `rpm-build` and `systemd-rpm-macros`):

```bash
packaging/rpm/build-rpm.sh
sudo dnf install ./dist/laptux-*.noarch.rpm
```

The spec is [`packaging/rpm/laptux.spec`](packaging/rpm/laptux.spec). Fedora is where it is built and tested. On openSUSE, use `./install.sh` until someone checks the package names there.
</details>

<details>
<summary><b>Arch Linux, CachyOS, EndeavourOS, Manjaro</b></summary>

**Not in the AUR yet.** The PKGBUILD is ready, but the AUR is not taking new accounts at the moment (December 2026), so it cannot be published there. Until then, install it with pacman in one of two ways. Either way `sudo pacman -R laptux` removes it cleanly. Without the AUR there are no automatic updates: install each new release the same way.

Download the `.pkg.tar.zst` from the [latest release](https://github.com/aangandhika/laptux/releases/latest) and install it:

```bash
sudo pacman -U ./laptux-*-any.pkg.tar.zst
```

Or let makepkg build that release from its source tarball, with the PKGBUILD the AUR will get:

```bash
git clone https://github.com/aangandhika/laptux.git
cd laptux/packaging/arch
makepkg -si
```

To build the checkout itself (for example `main`), run `packaging/arch/build-arch.sh`, then `sudo pacman -U dist/laptux-*.pkg.tar.zst`. If you installed with `./install.sh` before, run `./install.sh --uninstall` first: pacman refuses to overwrite files that no package owns.
</details>

<details>
<summary><b>Manual install with make</b></summary>

```bash
make
sudo make install                 # PREFIX=/usr/local and DESTDIR=... are supported
sudo systemctl enable laptux-restore.service
sudo systemctl enable --now laptux-shutdown.service
sudo make install-passwordless    # optional
```
</details>

## Usage

### Desktop app

Open **Laptux** from your app menu. The pages follow the vendor apps:

| Page | What you can do |
|---|---|
| **My device** | Battery level and state at a glance, power mode buttons, GPU state, quick toggles |
| **Battery** | Charging mode (Standard / Conservation / Rapid) or thresholds, charge to full while off, battery health, re-apply after restart |
| **Performance** | Power mode, GPU list with sleep state and telemetry, GPU mode |
| **Devices** | Fn Lock, keyboard backlight, touchpad, Always-on USB, camera, microphone, fan mode |
| **System** | Model, BIOS and EC versions, drivers, firmware updates, diagnostics with a copyable report |
| **Settings** | Theme, light/dark, language, close to tray, start at login |

Keyboard shortcuts: <kbd>F5</kbd> or <kbd>Ctrl</kbd>+<kbd>R</kbd> refreshes and <kbd>Ctrl</kbd>+<kbd>Q</kbd> quits.

### Command line

`laptux --help` prints the full command reference, and `laptux COMMAND --help` explains one command.

**Commands**

| Command | What it does |
|---|---|
| `laptux` or `laptux status [--json]` | Overview: battery, health and every setting |
| `laptux battery [--json]` | Battery health, capacity, cycle count and power draw |
| `laptux info` | Model, BIOS and EC versions, OS, kernel, CPU, memory and GPUs |
| `laptux list [--json]` | Every setting your laptop supports, with its ID, current value and accepted values |
| `laptux get ID` | Print one setting, for example `laptux get battery.charge_mode` |
| `laptux set ID VALUE` | Change one setting, for example `laptux set usb.always_on on` |
| `laptux report [--json]` | Everything Laptux sees: device (without serial numbers), drivers, the backend of every setting and why others are not used, sensors and checks. Paste it into bug and hardware reports |
| `laptux report --capture DIR` | Saves the relevant sysfs files as an archive, without serial numbers, UUIDs or MAC addresses. Check it before you attach it to an issue; it becomes a test fixture for your model |
| `laptux doctor` | Check drivers, kernel support and conflicts |
| `laptux bios [--json] [SEARCH]` | BIOS settings the firmware shows to Linux, read-only: type, value and accepted values. Passwords, serial numbers and asset tags are left out |

**Settings**

Each setting has a short command. Run it without a value to print the current value, for example `laptux conservation` prints `on` or `off`.

| Short command | Values | Setting ID | Notes |
|---|---|---|---|
| `conservation` | `on`, `off` | `battery.charge_mode` | Holds the battery at about 60–80% while plugged in. `off` returns to Standard. |
| `rapid` | `on`, `off` | `battery.charge_mode` | Rapid Charge. Turning it on turns Conservation mode off, because only one charging mode can be active. `off` returns to Standard. |
| `threshold` | `STOP` or `START-STOP`, for example `80` or `75-80` | `battery.charge_start_threshold`, `battery.charge_end_threshold` | ThinkPad and other laptops with charge thresholds. Both are written in an order the kernel accepts. |
| `profile` (or `mode`) | `quiet`, `balanced`, `performance` | `power.profile` | Same as <kbd>Fn</kbd>+<kbd>Q</kbd>. Some models add more, for example `max-power` on Legion models with Extreme Mode. |
| `fnlock` | `on`, `off` | `keyboard.fn_lock` | Same as <kbd>Fn</kbd>+<kbd>Esc</kbd>. |
| `usb` | `on`, `off` | `usb.always_on` | Always-on USB: charge gadgets while the laptop sleeps or is off. |
| `kbd` | `off`, `low`, `high`, `max` or a level number | `keyboard.backlight` | The number of levels depends on the keyboard. |
| `touchpad` | `on`, `off`, `auto` | `input.touchpad` | `auto` turns the touchpad off while a mouse is connected (GNOME). |
| `camera` | `on`, `off` | `camera.power` | Hardware camera switch, on models that have one. |
| `mic` | `on`, `off` | `audio.mic_mute` | `on` means muted. |
| `fan` | `silent`, `standard`, `dust`, `cooling` | `fan.mode` | Older IdeaPad models. Newer ones use the power mode instead. Gigabyte AERO and AORUS (experimental): `normal`, `silent`, `gaming`. |
| `gpu` | `hybrid`, `nvidia`, `integrated` | `gpu.mode` | Needs `prime-select` or `envycontrol`. Applies after a restart. |
| *(no short command)* | `auto`, `inhibit-charge`, `force-discharge` | `battery.charge_behaviour` | Use `laptux set battery.charge_behaviour VALUE`. Temporary; resets to `auto` after a reboot. |
| *(no short command)* | `on`, `off` | `fan.boost` | Maximum fan speed: Acer Turbo fan mode; MSI Cooler Boost, HP and Linuwu-Sense (experimental). `laptux set fan.boost on` |
| *(no short command)* | `0` to `100` (percent) | `fan.cpu_boost`, `fan.gpu_boost` | Dell Alienware and G: speeds the CPU or GPU fans up above the firmware's curve; `100` is full speed. `laptux set fan.cpu_boost 50` |
| *(no short command)* | `firmware`, or eight points `TEMPERATURE:SPEED` | `fan.cpu_curve`, `fan.gpu_curve`, `fan.mid_curve` | ASUS ROG and TUF: the fan speed in percent at each temperature in °C, run by the firmware. `laptux set fan.cpu_curve 30:0,40:10,50:20,60:35,70:50,80:70,90:90,100:100`. Curves that go down or are too slow when hot are refused ([details](docs/vendors/asus.md#fan-curves)). |
| *(no short command)* | `left`, `right` | `keyboard.fn_win_swap` | MSI: where the Fn key sits next to the Windows key (experimental). |
| *(no short command)* | `on`, `off` | `power.on_lid_open` | Samsung Galaxy Book: start the laptop when the lid opens. |
| *(no short command)* | `on`, `off` | `privacy.block_recording` | Samsung Galaxy Book: block the camera and microphone, like Fn+F10. |

On MSI laptops with the msi-ec DKMS driver, `profile` takes the shift modes (`eco`, `comfort`, `sport`, `turbo`; `quiet`, `balanced` and `performance` work too) and `fan` takes `auto`, `silent`, `basic` or `advanced`. These are experimental: turn them on in Settings, or add `--experimental` before the command, for example `laptux --experimental fan auto`.

The on/off switches (`conservation`, `rapid`, `fnlock`, `usb`, `camera`, `mic`) also accept `1`/`0`, `true`/`false`, `yes`/`no` and `enable`/`disable`.

> [!NOTE]
> `conservation off` and `rapid off` only leave their own mode. For example, `laptux rapid off` while Conservation mode is on changes nothing and tells you Rapid Charge is already off.

Only the settings that your hardware and kernel support are available. `laptux list` shows exactly what your laptop accepts.

**Examples**

```bash
laptux                          # overview
laptux conservation on          # keep the battery at ~60–80% while plugged in
laptux rapid on                 # Rapid Charge (turns Conservation mode off)
laptux rapid off                # back to Standard charging
laptux profile performance      # quiet | balanced | performance
laptux threshold 75-80          # ThinkPad and others: start/stop thresholds
laptux kbd high
laptux set battery.charge_behaviour inhibit-charge
laptux status --json            # machine-readable output
```

The CLI uses the language chosen in the app (English by default). Override it per command with `--lang`, for example `--lang id` or `--lang ja`.

Exit codes: `0` success, `1`/`2` warnings or errors from `doctor`, `3` invalid value, `4` setting not supported on this laptop, `5` the change failed (for example, authentication was cancelled).

### Try it without the hardware

```bash
./bin/laptux-gui --demo                         # simulated IdeaPad Gaming 3
./bin/laptux-gui --demo-profile thinkpad-t14    # also: ideapad-gaming-3-real, ideapad-legacy, legion-5, generic-only, msi-mainline, msi-dkms, galaxy-book4-ultra, matebook-14, magicbook-x16, laptop-13-amd, laptop-12th-gen, victus-16-d1, omen-16-wf1, alienware-m16, g15, nitro-5, predator-helios-16, rog-zephyrus-g14, tuf-gaming-a15, vivobook, aorus-16x, aero-15, latitude-7440, elitebook-840
./bin/laptux --demo-profile msi-dkms --experimental status
```

Demo mode never touches your real hardware.

## Files and settings

| Path | Contents | Written by |
|---|---|---|
| `~/.config/laptux/ui.json` | Theme, language, close-to-tray, last page, experimental features | the app (your user) |
| `~/.config/autostart/io.github.aangandhika.Laptux.desktop` | Start at login | the app (your user) |
| `/var/lib/laptux/state.json` | Battery settings to re-apply at boot/resume, and a charging mode lifted at power off | the helper (root) |
| `/etc/polkit-1/rules.d/50-laptux.rules` | Optional password-less rule | the installer |
| `/usr/libexec/laptux/laptux-helper` | Privileged helper | the package |

## How it works

```
GUI (GTK 4) ─┐                 ┌─ sysfs (ideapad_laptop, thinkpad_acpi, power_supply, platform_profile)
CLI ─────────┼─ feature registry ─┼─ D-Bus (power-profiles-daemon, UPower)        ← as your user
Tray (D-Bus) ┘   picks a backend  └─ tools (gsettings, wpctl, prime-select, fwupd)
                          │
                          └── privileged writes → pkexec → laptux-helper (root, validated)
```

Each setting is a *feature* with one or more *backends*. The registry picks the first backend that works on your machine. Two systemd units run without a background process: `laptux-restore.service` re-applies saved battery settings at boot (and a sleep hook after resume), and the stop command of `laptux-shutdown.service` lifts the charging mode at power off when Charge to full while off is on. Read [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the full picture and [docs/vendors/](docs/vendors/) for every kernel interface used, per vendor plugin and for the generic backends.

## Security model

- Settings that only need your user account are changed directly as you. These are the power mode (via power-profiles-daemon), the keyboard backlight (UPower), the touchpad and the microphone.
- Everything else goes through `laptux-helper`, started with `pkexec`. The helper:
  - accepts only `set <known-setting> <value>`, `restore`, `shutdown`, `set-restore on|off` and `set-full-charge-off on|off`;
  - never takes file paths from the caller;
  - checks every value against what the hardware advertises;
  - refuses user-level settings, so nothing runs as root that shouldn't.
- The optional rule (`./install.sh --passwordless`) lets members of `sudo`, `wheel` or `admin` skip the password, but only while they are logged in locally and their session is active.

See [SECURITY.md](SECURITY.md) to report a vulnerability.

## Troubleshooting and FAQ

Start with `laptux doctor`. It checks drivers, kernel support and conflicting tools.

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
- auto-cpufreq, with `enable_thresholds = true`
- a GNOME battery extension
- GNOME Settings → Power → "Preserve Battery Health"

Keep only one of them. The dashboard, `laptux status` and `laptux doctor` name the tool that interferes.
</details>

<details>
<summary><b>The battery stays at 100% after turning Conservation mode on</b></summary>

That's expected. Conservation mode stops charging; it does not drain the battery. Use the laptop on battery until it drops below the limit.
</details>

<details>
<summary><b>Can the battery still charge to 100% when I need it?</b></summary>

Yes. For one full charge, switch the charging mode to Standard and back later. To get a full battery after every shut down, turn on **Battery → Charge to full while off**: the limit holds while the laptop runs and is lifted only while it is off. If you dual boot, the limit stays lifted in the other system until Linux starts again. Details: [docs/vendors/generic.md](docs/vendors/generic.md#charge-to-full-while-off).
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

Another tool sets it too: TLP without `tlp-pd`, auto-cpufreq with `platform_profile`, TuneD without `tuned-ppd`, system76-power, asusd that Laptux cannot reach, or Div Acer Manager Max. The dashboard and `laptux status` name it and say what to do; [docs/vendors/generic.md](docs/vendors/generic.md#conflicts-with-other-tools) lists every case.
</details>

<details>
<summary><b>Is there a Flatpak, Snap or AppImage?</b></summary>

No, and not by accident. Laptux changes firmware settings through a small root helper, a polkit rule and two systemd units. All of them have to be installed on the system itself:

- Flatpak and Snap apps run in a sandbox that may not write to `/sys` or start `pkexec`.
- An AppImage cannot install a polkit policy or a systemd unit.

Any of them would ship a Laptux that cannot change a battery setting, or one that asks you to install those system files by hand. On any distribution with systemd and polkit, `./install.sh` does it for you, and the `.deb`, `.rpm` and Arch packages cover the main families.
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

Contributions of every size are welcome: bug reports, hardware reports, translations, docs and code. You don't need a laptop of any of these brands, because demo mode simulates 26 different machines.

```bash
git clone https://github.com/aangandhika/laptux.git && cd laptux
make test                         # unit tests, no hardware needed
./bin/laptux-gui --demo       # run the GUI from source
```

Please read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request, and follow our [Code of Conduct](CODE_OF_CONDUCT.md). For questions, see [SUPPORT.md](SUPPORT.md).

## Roadmap

New brands and cross-cutting features are planned as small work packages in [docs/roadmap/](docs/roadmap/README.md): fan curves, on ASUS today, next a curve editor in the app and Gigabyte, where the firmware runs the curve, then Framework, Lenovo Legion, Acer, ThinkPad and HP through a small service that hands the fans back to the firmware whenever it stops. Each package lists its kernel sources and steps, so anyone can pick one up.

Also planned:

- [ ] Backend for the mainline `lenovo-wmi-other` firmware-attributes interface: Legion/LOQ power limits and fan control
- [ ] Notifications when battery health drops
- [ ] Packages in distribution repositories (AUR, a Fedora COPR, a PPA), so updates come with the system's own updates
- [ ] More real-hardware test reports, collected in a compatibility list
- [ ] Native-speaker review of all translations

Have an idea? [Open a feature request](https://github.com/aangandhika/laptux/issues/new?template=feature_request.yml).

## Acknowledgements

- The Linux kernel developers of `ideapad_laptop`, `thinkpad_acpi`, the power-supply class and `platform_profile`, who made all of this possible with stable, documented interfaces.
- The [msi-ec](https://github.com/MControlSuite/msi-ec) developers, who mapped the embedded controllers of hundreds of MSI laptops.
- [power-profiles-daemon](https://gitlab.freedesktop.org/upower/power-profiles-daemon), [UPower](https://gitlab.freedesktop.org/upower/upower) and [fwupd](https://github.com/fwupd/fwupd).
- [LenovoLegionLinux](https://github.com/johnfanv2/LenovoLegionLinux) for pioneering Legion support on Linux.
- Earlier community scripts that inspired the feature list: [niizam/vantage](https://github.com/niizam/vantage) and [yashbhangale/lenovo-vantage-features-for-linux](https://github.com/yashbhangale/lenovo-vantage-features-for-linux).

## License

Laptux is free software, licensed under the [GNU General Public License v3.0 or later](LICENSE).
