# Contributing

Thanks for helping. Bug reports from real hardware, new hardware backends, translations and UI improvements are all welcome.

## Development setup

```bash
git clone https://github.com/YOUR-USERNAME/lenovo-control.git
cd lenovo-control
# Debian/Ubuntu: sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 gettext
# Fedora:        sudo dnf install python3-gobject gtk4 libadwaita gettext
# Arch:          sudo pacman -S python-gobject gtk4 libadwaita gettext

./bin/lenovo-control --demo        # GUI against a simulated IdeaPad Gaming 3
./bin/lenovoctl --demo status      # CLI against the same machine
make test                          # unit tests
make check                         # tests + translation coverage
xvfb-run dbus-run-session python3 tests/gui_smoke.py   # clicks through the GUI and tray headlessly
```

Everything runs from the source tree; nothing has to be installed. Without `--demo`, the source checkout talks to your real hardware. Privileged changes then go through `pkexec ./bin/lenovo-control-helper`, and polkit asks for your password because the policy only covers the installed path.

Demo profiles live in `lenovo_control/demo.py` (`ideapad-gaming-3`, `ideapad-legacy`, `legion-5`, `thinkpad-t14`, `generic`). They build a fake `/sys`, `/proc` and `/etc` tree under `~/.cache/lenovo-control/demo/`. Use `--demo-reset` to start fresh.

## Project layout

```
lenovo_control/
  sysfs.py          all file access (resolved against a fake root in demo/tests)
  commands.py       external tools (busctl, gsettings, wpctl, prime-select...)
  device.py         DMI + system information
  battery.py        read-only battery health
  gpu.py            GPU list and runtime power state
  features/         one class per backend, registered in features/__init__.py
  helper.py         privileged helper (pkexec / systemd)
  privileged.py     decides direct vs. helper
  state.py          settings re-applied at boot/resume
  doctor.py         diagnostics
  cli.py            lenovoctl
  gui/              GTK 4 + libadwaita app
po/                 translations (id.po, template lenovo-control.pot)
data/               desktop file, AppStream, icon, polkit, systemd
packaging/          deb, Arch, RPM
```

## Adding hardware support

1. Find the kernel interface (see [docs/HARDWARE.md](docs/HARDWARE.md)). Prefer mainline sysfs attributes or standard D-Bus services over raw ACPI calls.
2. Add a backend class in `lenovo_control/features/`. Subclass `Feature` (sysfs) or `CommandFeature` (external tool or D-Bus) and implement `available()`, `get()`, `set()`, plus `choices()` for choice settings. Set `privileged`, `persist` and `needs_reboot` correctly.
3. Register it in `CANDIDATES` in `features/__init__.py`. Order matters: the first available backend wins.
4. Add or extend a demo profile in `demo.py` and write tests in `tests/`.
5. Mark user-visible strings with `_()` (or `N_()` for constants), then run `make pot` and update `po/id.po`.

Rules for the helper: it must never accept paths from the caller, every value must be validated with `Feature.parse()`, and user-level settings (D-Bus as the user, gsettings) must stay `privileged = False` so they are never run as root.

## Translations

1. `make pot` regenerates `po/lenovo-control.pot`.
2. Copy it to `po/<lang>.po` (or update the existing file) and translate the `msgstr` lines. Keep `{placeholders}` unchanged.
3. `make check` reports missing strings. `./bin/lenovo-control --demo --lang <lang>` shows the result immediately, without compiling.
4. Add the language, in its own name, to `LANGUAGES` in `lenovo_control/i18n.py` (and to `RTL_LANGUAGES` if it is written right-to-left).
5. Optionally translate `GenericName`/`Comment` in the desktop file and the `<message>` in the polkit policy.

## Reporting hardware results

Please include:

* `lenovoctl doctor --report`
* Your exact model (for example *IdeaPad Gaming 3 15ACH6*) and BIOS version
* What happened compared with Lenovo Vantage on Windows, if you know

## Style

* Python 3.9+, standard library only outside the GUI.
* Keep the core (`lenovo_control/*.py`, `features/`) free of GTK imports so the CLI and helper work without a desktop.
* User-facing text: short, plain sentences, sentence case.
