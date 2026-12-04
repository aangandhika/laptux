# Framework

The Framework plugin lives in `laptux/vendors/framework/`. It is used when the DMI `sys_vendor` is `Framework`. Framework laptops use a ChromeOS-style embedded controller (EC), and the mainline ChromeOS EC drivers expose it through standard interfaces: the [generic backends](generic.md) do all the work. The plugin names the laptop, shows the EC firmware version and explains when the firmware keeps the charge limit to itself.

**Support status: unverified.** The `framework/laptop-13-amd` and `framework/laptop-12th-gen` fixtures are synthetic, and `docs/hardware/` has no report from a real Framework laptop yet. A [hardware report](https://github.com/aangandhika/laptux/issues/new?template=hardware_report.yml) from your model helps.

## Drivers

| Driver | Module | Since | What it gives |
|---|---|---|---|
| `cros_ec_lpc` | `cros_ec_lpcs` | — | Finds the EC: by DMI `Laptop`, `Laptop (12th Gen Intel Core)` and `Laptop (13th Gen Intel Core)` (Microchip EC), and by `product_family` `Laptop` for every other model (13 and 16 AMD Ryzen, Intel Core Ultra) |
| `cros_charge-control` | `cros_charge_control` | Linux 6.11 | `charge_behaviour`, and the thresholds the EC supports |
| `cros_ec_hwmon` | `cros_ec_hwmon` | Linux 6.11 | Temperatures and fan speeds (hwmon `cros_ec`, labels from the EC) |
| `cros_kbd_led_backlight` | `cros_kbd_led_backlight` | — | The LED `chromeos::kbd_backlight` (0–100), when the EC reports a PWM keyboard backlight |

**How the laptop is named.** Framework puts the model in DMI `product_name` (`Laptop (12th Gen Intel Core)`, `Laptop 13 (AMD Ryzen 7040Series)`) and `Laptop` in `product_family`. Laptux shows "Framework" followed by the product name (`support.describe_device()`). The product line (Laptop 12, 13 or 16) comes from the `[[series]]` keywords in `devices.toml`.

## Settings

| Setting | Feature ID | Interface | Backend | Tier | Root | Restored at boot |
|---|---|---|---|---|:---:|:---:|
| Start charging below | `battery.charge_start_threshold` | `power_supply/BAT1/charge_control_start_threshold` (EC charge control v3) | generic | stable | ✔︎ | ✔︎ |
| Stop charging at | `battery.charge_end_threshold` | `power_supply/BAT1/charge_control_end_threshold` (v2 and v3) | generic | stable | ✔︎ | ✔︎ |
| Charge behaviour | `battery.charge_behaviour` | `power_supply/BAT1/charge_behaviour` (`auto`, `inhibit-charge`, `force-discharge`) | generic | stable | ✔︎ | |
| Keyboard backlight | `keyboard.backlight` | UPower, else LED `chromeos::kbd_backlight` | generic | stable | — / ✔︎ | |
| Power mode | `power.profile` | power-profiles-daemon, else `platform_profile` | generic | stable | — / ✔︎ | |

Temperatures and fan speeds appear on the Performance page as "EC · …", with the sensor names the EC reports.

## Charge limit

`cros_charge-control` works with the EC's standard charge-control command. What it offers depends on the command's version: v1 only `charge_behaviour`, v2 also the stop threshold (the start is fixed), v3 both thresholds. Values go from 0 to 100, and the stop must not be below the start; Laptux writes both in an order that keeps that true.

**Framework's own charge limit.** Many Framework ECs have a separate charge-limit command of their own. When the EC has it, `cros_charge-control` refuses to load ("Framework charge control detected, preventing load"), so there are no standard thresholds. Laptux then says so on the Diagnostics page and the dashboard: "The charge limit is kept by the Framework firmware". Set the limit in the BIOS setup, or with Framework's `framework_tool --charge-limit`.

The module parameter `cros_charge_control.probe_with_fwk_charge_control=1` makes the driver load anyway. Laptux never sets module parameters, and Framework users report mixed results with it, so try it only if you know how to undo it.

## EC firmware

`/sys/class/chromeos/cros_ec/version` lists the read-only and read-write firmware copies and which one runs. Diagnostics show the running one ("EC firmware …"), and `laptux report --capture` keeps the file.

## Diagnostics

`support.checks()` reports:

- **The cros_ec_lpcs driver is not loaded**, with a link to this page (also on the dashboard): charge control, fan readings and the keyboard backlight need it.
- **EC firmware …**: the running EC firmware.
- **The charge limit is kept by the Framework firmware**, with a link to this page (also on the dashboard), when there is a battery but no standard threshold.

## Per-model data: `devices.toml`

Same format as [Lenovo](lenovo.md#per-model-data-devicestoml). Today the file has the Laptop 12, 13 and 16 product lines and no model entries.

## Fixtures and tests

| Fixture | Shows |
|---|---|
| `framework/laptop-13-amd` | An EC with the standard charge control v3: start/stop thresholds, charge behaviour, keyboard backlight, EC sensors |
| `framework/laptop-12th-gen` | An EC with Framework's own charge limit: no standard thresholds, the firmware note |

Both are synthetic. `tests/test_framework.py` covers naming, the generic backends and writes through the helper, the EC sensors, the EC firmware version, the diagnostics and the capture.

## Not implemented (yet)

- Fan control: `cros_ec_hwmon` offers PWM control on ECs that support it; fan curves through it are roadmap package PK-X08.
- Framework's own charge-limit command, input modules, the LED matrix and other `framework_tool` features: Laptux talks only to kernel interfaces.

## Checking a new machine

```bash
laptux report
cat /sys/class/dmi/id/sys_vendor /sys/class/dmi/id/product_name /sys/class/dmi/id/product_family
cat /sys/class/chromeos/cros_ec/version
ls /sys/class/power_supply/BAT1/ | grep -E 'charge_(control|behaviour)'
sudo dmesg | grep -i 'charge control'
```
