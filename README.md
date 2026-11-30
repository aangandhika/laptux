# Lenovo Control

**Battery Conservation mode, Rapid Charge, power modes and device settings for Lenovo laptops on Linux.**
A community-made alternative to the Windows-only Lenovo Vantage, built on the standard interfaces of the Linux kernel.

🇮🇩 [Baca dalam Bahasa Indonesia](README.id.md)

> Not affiliated with, endorsed by, or sponsored by Lenovo. "Lenovo", "IdeaPad", "Legion", "ThinkPad", "Yoga", "LOQ" and "ThinkBook" are trademarks of Lenovo, used here only to describe compatible hardware.

![Lenovo Control dashboard](docs/screenshots/dashboard.png)

## Why

If you keep your laptop plugged in all day, charging the battery to 100% non-stop wears it out and can make it swell. On Windows, Lenovo Vantage fixes that with **Conservation mode**: the battery stops charging at about 60–80% (depending on the model), and from then on the laptop runs straight from the adapter while the battery rests.

You don't need Lenovo software for that on Linux. The kernel's `ideapad_laptop` driver has talked to the same embedded controller since Linux 4.14. This app gives it a proper interface, plus the other things you'd use Vantage for.

| | |
|---|---|
| ![Battery page](docs/screenshots/battery.png) | ![Themes](docs/screenshots/themes.png) |

## Features

| Feature | Works on | Linux interface | Needs root |
|---|---|---|---|
| Conservation mode | IdeaPad, IdeaPad Gaming, Legion, LOQ, Yoga, ThinkBook | `charge_types` = `Long_Life` (6.17+), or `VPC2004:*/conservation_mode` | yes¹ |
| Rapid Charge | Models that report it | `charge_types` = `Fast` (6.19+) | yes¹ |
| Start/stop charge thresholds | ThinkPad, ASUS, Framework and others | `charge_control_{start,end}_threshold` | yes¹ |
| Pause charging / discharge on adapter | ThinkPad | `charge_behaviour` | yes¹ |
| Battery health, capacity, cycles, power draw | Any laptop | `/sys/class/power_supply` | no |
| Power mode (Quiet / Balanced / Performance, Fn+Q) | Most modern laptops | power-profiles-daemon / tuned-ppd, or `platform_profile` | no / yes¹ |
| Fn Lock, Always-on USB, camera power, fan mode | IdeaPad family | `VPC2004:*` attributes | yes¹ |
| Keyboard backlight | Any | UPower, or LED class | no / yes¹ |
| Touchpad on/off | GNOME | gsettings (works on Wayland) | no |
| Microphone mute | Any | PipeWire (`wpctl`) / PulseAudio | no |
| Hybrid GPU status (sleeping/active) and NVIDIA telemetry | NVIDIA hybrid laptops | PCI runtime PM (never wakes the GPU) | no |
| GPU mode (hybrid / NVIDIA / integrated) | Ubuntu family, Arch, Fedora | `prime-select` or `envycontrol` | yes¹ |
| Firmware update check | Models on LVFS | fwupd | no |
| Diagnostics and conflict detection | Any | TLP, UPower, GNOME extensions, drivers | no |

¹ Through a small helper started with `pkexec`, so you are asked for your password once (or never, see below).

Also included:

* **Tray icon.** Closing the window keeps the app running in the tray. Left-click the icon to open the window again; the right-click menu has the battery status, Conservation mode, Rapid Charge, the power modes and **Quit**. Optionally it starts hidden at login.
* **17 languages:** English (default), Bahasa Indonesia, 中文（简体）, हिन्दी, Español, Français, العربية, বাংলা, Português, Русский, اردو, Deutsch, 日本語, Türkçe, Tiếng Việt, 한국어 and ไทย. The app starts in English; pick another language under Settings and the window switches instantly. Arabic and Urdu are laid out right-to-left.
* A command-line tool (`lenovoctl`), automatic re-apply after boot and resume, 9 color themes and light/dark mode.

Features show up only when the laptop and kernel actually support them; nothing is hard-coded per model.

## Install

Requirements: Python 3.9+, GTK 4, libadwaita 1.4+ (Ubuntu 24.04+, Debian 13+, Fedora 39+, current Arch), polkit. The command-line tool needs only Python.

### Any supported distribution (Ubuntu/AnduinOS/Mint/Pop!_OS, Fedora, Arch/CachyOS/EndeavourOS, openSUSE)

```bash
git clone https://github.com/YOUR-USERNAME/lenovo-control.git
cd lenovo-control
./install.sh
```

The script installs the dependencies with your package manager, installs the app, enables the restore service, and asks whether admin users may change settings without typing a password. Options: `--passwordless`, `--no-passwordless`, `--cli-only`, `--no-deps`, `--uninstall [--purge]`.

### .deb package

```bash
make deb                     # creates dist/lenovo-control_<version>_all.deb
sudo apt install ./dist/lenovo-control_*_all.deb
```

### Arch Linux

```bash
cd packaging/arch && makepkg -si
```

### Fedora / openSUSE

See [`packaging/rpm/lenovo-control.spec`](packaging/rpm/lenovo-control.spec).

### Manually

```bash
make && sudo make install        # PREFIX=/usr/local and DESTDIR=... are supported
sudo systemctl enable lenovo-control-restore.service
```

## Use it

Open **Lenovo Control** from your app menu. Or use the terminal:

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
lenovoctl status --json            # for scripts and status bars
```

The CLI uses the language chosen in the app (English by default). Override it with `--lang`, for example `--lang id`, `--lang ja` or `--lang zh_CN`.

## How it works

* **No custom kernel module, no `acpi_call`, no hard-coded ACPI paths.** Only interfaces provided by mainline Linux drivers (`ideapad_laptop`, `thinkpad_acpi`, the power-supply class, `platform_profile`) and standard desktop services (power-profiles-daemon, UPower, PipeWire, gsettings).
* **Privileges.** Settings that only need your user account (power mode via power-profiles-daemon, keyboard backlight via UPower, touchpad, microphone) are changed directly. Everything else goes through `lenovo-control-helper`, started with `pkexec`. The helper accepts only `set <known-setting> <validated-value>`, `restore` and `set-restore on|off`, never takes file paths, and checks each value against what the hardware advertises.
* **Password-less mode (optional).** `./install.sh --passwordless` adds a polkit rule that lets members of `sudo`/`wheel`/`admin` change settings without a password while sitting at the machine, like Vantage. Without it, polkit asks once and remembers for a few minutes.
* **Restore.** Battery settings you choose are saved in `/var/lib/lenovo-control/state.json` and re-applied by `lenovo-control-restore.service` at boot and by a system-sleep hook after resume. Most Lenovo firmware remembers them anyway, so this is a safety net. You can turn it off on the Battery page.

## Troubleshooting

Run `lenovoctl doctor` first. Common cases:

* **"No battery charge control found".** Check that the driver is loaded (`lsmod | grep ideapad`). Some budget models don't expose Conservation mode to Linux at all.
* **Rapid Charge is missing.** It needs Linux 6.19 or newer, and only appears if the firmware reports support.
* **Conservation mode turns itself off.** Another tool is managing charging too: TLP with `START/STOP_CHARGE_THRESH_BAT0`, a GNOME battery extension, or GNOME Settings → Power → "Preserve Battery Health". Use only one. `doctor` detects these.
* **The battery stays at 100% after turning Conservation mode on.** That's expected. It won't discharge on its own; it simply stops charging. Use it on battery until it drops below the limit.
* **Power mode keeps changing back.** TLP and power-profiles-daemon are probably both installed. Keep only one.
* **No tray icon / closing the window quits the app.** Your desktop has no tray. Ubuntu and its derivatives ship the AppIndicator extension; on stock GNOME install and enable "AppIndicator and KStatusNotifierItem Support". KDE Plasma, Cinnamon, XFCE and Budgie work out of the box.
* **Some language shows boxes instead of letters.** Install the Noto fonts: `sudo apt install fonts-noto-core fonts-noto-cjk` (Fedora: `google-noto-sans-fonts google-noto-sans-cjk-fonts`).

## Contributing

You don't need a Lenovo laptop to contribute. Every part of the app, including the GUI, runs against simulated laptops:

```bash
./bin/lenovo-control --demo                         # IdeaPad Gaming 3 (default)
./bin/lenovo-control --demo-profile thinkpad-t14    # ideapad-legacy, legion-5, thinkpad-t14, generic
./bin/lenovoctl --demo status
make test                                           # unit tests, no hardware needed
```

See [CONTRIBUTING.md](CONTRIBUTING.md) to add hardware support or a translation, and [docs/HARDWARE.md](docs/HARDWARE.md) for the kernel interfaces used. Reports from real machines are very welcome: please attach the output of `lenovoctl doctor --report`.

## License

GPL-3.0-or-later. See [LICENSE](LICENSE).
