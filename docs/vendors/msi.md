# MSI

The MSI plugin lives in `laptux/vendors/msi/`. It is used when the DMI `sys_vendor` starts with `Micro-Star International` or `MICRO-STAR INT`, the same values the kernel's msi-ec driver matches. Everything MSI-specific goes through the **msi-ec** driver, which talks to the laptop's embedded controller (EC). Laptux never installs or builds that driver, never loads kernel modules, and never writes to the EC directly.

**Support status: unverified.** Both MSI fixtures are synthetic, and `docs/hardware/msi.md` has no test on real hardware yet. A [hardware report](https://github.com/aangandhika/laptux/issues/new?template=hardware_report.yml) from your model helps.

## Two msi-ec drivers

msi-ec recognises a laptop by the **firmware version of its EC** (for example `1583EMS1.111`), not by the model name. Two laptops of the same model can therefore differ after a BIOS update.

| | msi-ec in the official kernel | msi-ec DKMS |
|---|---|---|
| Where | `drivers/platform/x86/msi-ec.c`, Linux 6.4 and newer | [MControlSuite/msi-ec](https://github.com/MControlSuite/msi-ec) (formerly BeardOverflow/msi-ec), built for your kernel by DKMS |
| Firmware list | short; needs an exact version match | long; ignores the last two characters (`1583EMS1.1` matches `1583EMS1.111`) |
| What it adds | charge thresholds in `power_supply` | the same thresholds, plus the platform device `/sys/devices/platform/msi-ec/` (power and fan modes, Cooler Boost, webcam, Fn/Windows keys, firmware version) and the `msiacpi::kbd_backlight` LED |
| In Laptux | **stable**: the charge limit | the charge limit and keyboard backlight are **stable**; everything under `msi-ec/` is **experimental** |

When the EC firmware is not on its list, the driver does not load at all, so there is no charge limit either. Supported firmware: [discussion #277](https://github.com/BeardOverflow/msi-ec/discussions/277) and `msi-ec.c` of each driver.

**Tier follows the interface** (SPEC.md §9): the thresholds are standard `power_supply` attributes and stay stable even when the DKMS driver provides them. The attributes under `/sys/devices/platform/msi-ec/` exist only in the out-of-tree driver, so they are experimental.

## Settings

| Setting | Feature ID | Interface | Backend | Tier | Root | Restored at boot |
|---|---|---|---|---|:---:|:---:|
| Stop charging at | `battery.charge_end_threshold` | `power_supply/BAT*/charge_control_end_threshold` | generic | stable | ✔︎ | ✔︎ |
| Keyboard backlight | `keyboard.backlight` | UPower, else LED `msiacpi::kbd_backlight` (DKMS) | generic | stable | — / ✔︎ | |
| Power mode | `power.profile` | `msi-ec/shift_mode`, choices from `available_shift_modes` | MSI `ShiftMode` | experimental | ✔︎ | |
| Fan mode | `fan.mode` | `msi-ec/fan_mode`, choices from `available_fan_modes` | MSI `FanMode` | experimental | ✔︎ | |
| Cooler Boost | `fan.boost` | `msi-ec/cooler_boost` (`on`/`off`) | MSI `CoolerBoost` | experimental | ✔︎ | |
| Camera | `camera.power` | `msi-ec/webcam` (`on`/`off`) | MSI `Webcam` | experimental | ✔︎ | |
| Fn and Windows keys | `keyboard.fn_win_swap` | `msi-ec/fn_key` (`left`/`right`) | MSI `FnKeyPosition` | experimental | ✔︎ | |

The driver shows an attribute only when it knows where this EC firmware keeps it, so each backend checks its own file. Choices come from the driver's lists; `fn_key` has no list, so its two values come from the driver's README.

## Experimental features

Experimental settings stay hidden until you turn them on:

- **App:** Settings → Advanced → **Experimental features**. A warning comes first: "These features use a driver that isn't part of the official kernel. They may be unstable on some models. Turn them on only if you understand the risk." Each experimental setting then carries an "Experimental" badge.
- **CLI:** the same choice applies (`~/.config/laptux/ui.json`, `"experimental_features": true`). Add `--experimental` to use them for one command, for example `laptux --experimental set fan.boost on`. Without it, `laptux set fan.boost on` explains that the setting is experimental.

Laptux never re-applies experimental settings at boot or after resume. The privileged helper picks backends the same way as the app: the app passes `--experimental` when the switch is on, and the restore service never does.

## Charge limit

The EC keeps a single value: the stop threshold. The start threshold is always 10% below it (`start = stop - 10`), in both drivers. Laptux therefore offers only "Stop charging at" on MSI laptops; the plugin hides `battery.charge_start_threshold` (`DISABLE`). The driver accepts stops from 10 to 100.

`laptux threshold 80` sets the stop threshold. `laptux threshold 75-80` also works, but the start part is ignored.

## Power mode (shift mode)

| Value | Label | What it does |
|---|---|---|
| `eco` | Eco | lowest clock speeds and power draw |
| `comfort` | Comfort | balanced |
| `sport` | Sport | full clock speeds |
| `turbo` | Turbo | highest power limits, with overclocking |

Each EC firmware offers its own subset; the Katana GF66 12UE (configuration G2_1) has `eco`, `comfort` and `turbo`. The driver may report `unspecified` before anything was set: Laptux shows "Not set" and offers no button for it.

With experimental features on, Laptux's power mode is the shift mode and no longer power-profiles-daemon. The power mode in GNOME's quick settings stays a separate setting.

The CLI understands the usual words: `laptux profile quiet` picks Eco, `balanced` picks Comfort, `performance` picks Sport (or Turbo when there is no Sport).

## Fan mode

| Value | Label | What it does |
|---|---|---|
| `auto` | Auto | the firmware sets the fan speed from the temperature |
| `silent` | Silent (fans off) | **stops the fans** |
| `basic` | Basic | one fixed fan speed stored in the firmware |
| `advanced` | Advanced | the fan curve stored in the firmware |

`silent` turns the fans off. The laptop can overheat under load, so Laptux warns after you choose it, in the app and in the CLI. Laptux does not edit fan curves.

## Not used

- `webcam_block`, `super_battery`: not part of v1.
- `cpu/realtime_temperature`, `cpu/realtime_fan_speed`, `gpu/...`: these are not hwmon sensors, and Laptux reads sensors from hwmon only (SPEC.md §11.1). They do appear in `laptux report --capture`.
- **Never:** the debug attributes (`debug/ec_dump`, `ec_get`, `ec_set`) and the driver's `firmware=` override. `laptux report --capture` skips the debug files too.

## MControlCenter

[MControlCenter](https://github.com/MControlSuite/MControlCenter) changes the same msi-ec attributes. When it is installed, the Diagnostics page warns that the two apps undo each other's changes. Use one at a time.

## Diagnostics

`laptux doctor` and the Diagnostics page show (`support.checks()`):

- **EC firmware:** the version msi-ec reports (DKMS only).
- **The msi-ec driver is not loaded:** it is not installed, or it does not support this EC firmware. Shown on the dashboard too, with a link to this page.
- **msi-ec from the official kernel: charge limits only:** the other settings need the DKMS driver and Experimental features.
- **msi-ec does not support this EC firmware:** the platform device exists but offers nothing (the driver's debug mode).
- **More MSI settings are available:** the DKMS driver offers experimental settings that are still turned off.
- **MControlCenter is installed.**
- **Model notes** from `devices.toml`, under "About the …".

## Checking the EC firmware

- **DKMS driver:** `cat /sys/devices/platform/msi-ec/fw_version`, or System → Diagnostics in Laptux.
- **Official kernel:** after `sudo modprobe msi-ec`, `sudo dmesg | grep -i msi` prints `Firmware version is not supported: '…'` when the driver does not know it.
- **Windows:** the BIOS setup screen may show the EC version (Main → System Information).

Compare the version with [discussion #277](https://github.com/BeardOverflow/msi-ec/discussions/277) and `msi-ec.c`.

## Installing the DKMS driver

Follow the [msi-ec README](https://github.com/MControlSuite/msi-ec#installation): it covers DKMS, the AUR, Fedora COPR and Debian packages. You need the kernel headers. With Secure Boot on, the module must be signed with a key your firmware trusts; your distribution's DKMS documentation explains how. Uninstall any other copy of msi-ec first. Laptux does not install kernel modules (SPEC.md §16).

## Naming

MSI puts the model in DMI `product_name` (`Katana GF66 12UE`) and the board in `board_name` (`MS-1583`). Laptux shows "MSI Katana GF66 12UE" with machine type MS-1583. The product line comes from the `[[series]]` keywords in `devices.toml` (Katana, Sword, Cyborg, Pulse, Crosshair, Bravo, Alpha, Stealth, Raider, Vector, Titan, Creator, Prestige, Summit, Modern, Thin).

## Per-model data: `devices.toml`

Same format as [Lenovo](lenovo.md#per-model-data-devicestoml). Today the file has one entry:

| Match | Note |
|---|---|
| `board_name = "MS-1583"` (Katana GF66 12U, Pulse GL66 12U, Crosshair 15 B12U) | With BIOS E1583IMS.112 this board reports EC 1583EMS1.111, which the official kernel's driver does not know (it lists only 1583EMS1.109), so even the charge limit needs the DKMS driver. See [docs/hardware/msi.md](../hardware/msi.md). |

## Fixtures and tests

| Fixture | Shows |
|---|---|
| `msi/msi-mainline` | GF63 Thin 11UC (EC 16R6EMS1.104), msi-ec of the official kernel: only the stop threshold |
| `msi/msi-dkms` | Katana GF66 12UE (EC 1583EMS1.111, configuration G2_1), msi-ec DKMS: every experimental setting, the keyboard backlight, power-profiles-daemon |

Both are synthetic. `tests/test_msi.py` checks that the mainline fixture shows only the charge limit, that the DKMS fixture shows its extra settings only with experimental features on, the choices read from the driver, the helper (with and without `--experimental`, values outside the driver's lists, the write manifest), restore, the CLI, the diagnostics and the capture.

## Checking a new machine

```bash
laptux report
cat /sys/class/dmi/id/sys_vendor /sys/class/dmi/id/product_name /sys/class/dmi/id/board_name
ls /sys/class/power_supply/BAT*/charge_control_*_threshold
ls /sys/devices/platform/msi-ec/ && cat /sys/devices/platform/msi-ec/fw_version
cat /sys/devices/platform/msi-ec/available_shift_modes /sys/devices/platform/msi-ec/available_fan_modes
```
