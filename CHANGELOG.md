# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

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
- **`lenovoctl`** command-line tool with shortcuts and JSON output.
- **Privileged helper** started through pkexec, with strict validation, an optional password-less polkit rule, and restore at boot and after resume.
- **Demo mode** with five simulated laptops, unit tests and a headless GUI and tray smoke test.
- **Packaging**: cross-distribution `install.sh`, Makefile, `.deb` build script, Arch PKGBUILD and RPM spec.

[Unreleased]: https://github.com/aangandhika/lenovo-control/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/aangandhika/lenovo-control/releases/tag/v0.1.0
