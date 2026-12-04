# Acer

The Acer plugin lives in `laptux/vendors/acer/`. It is used when the DMI `sys_vendor` is `Acer`. It covers Predator and Nitro gaming laptops through the mainline **`acer-wmi`** driver, the battery health mode of **`acer-wmi-battery`** (Linux 7.4) on Predator, Nitro, Aspire and Swift models, and, as experimental, the out-of-tree **Linuwu-Sense** module. Power modes, temperatures, fan speeds and the health mode use standard interfaces that the [generic backends](generic.md) handle; the plugin adds Acer's names for them, a maximum fan speed switch, naming and driver checks.

**Support status: unverified.** The `acer/nitro-5` and `acer/predator-helios-16` fixtures are synthetic, and `docs/hardware/` has no report from a real Acer laptop yet. A [hardware report](https://github.com/aangandhika/laptux/issues/new?template=hardware_report.yml) from your model helps.

## Which laptops the drivers know

`acer-wmi` enables its gaming features per model (a part of DMI `product_name`, table `acer_quirks`):

| Models | Power modes and sensors | Fan control (Linux 6.19+) |
|---|:---:|:---:|
| Predator PH16-71, PHN16-71 (Helios Neo 16), PH18-71 | ✔︎ | |
| Predator PH16-72, PHN16-72 (Helios Neo 16), PT14-51 | ✔︎ | ✔︎ |
| Nitro AN515-58, AN16-41, ANV15-51 | ✔︎ | ✔︎ |
| Aspire A315-58G (Linux 7.4) | sensors only | |

On other Predator and Nitro laptops the module option `predator_v4=1` turns on the power modes and sensors (`options acer_wmi predator_v4=1` in a file under `/etc/modprobe.d/`). It calls the same firmware methods as on the listed models; if your laptop misbehaves, remove it again. Laptux never sets module options, and never uses the driver's `ec_raw_mode`.

`acer-wmi-battery` (Linux 7.4) offers the health mode on the models in its own table, among them Aspire A315 and A715 models, Swift SF314, SFE16, SFG16, SFX14, SFX16, Nitro AN515-57, AN515-58, AN517-54, ANV15-51 and Predator PHN16-71. On other Acer laptops it only adds the battery temperature.

**How the laptop is named.** Acer puts the model in DMI `product_name` ("Predator PH16-72", "Nitro AN515-58"); Laptux shows "Acer Predator PH16-72" (`support.describe_device()`). Predator and Nitro are product lines in `devices.toml`. Acer's DMI fields have no machine type worth showing.

## Settings

| Setting | Feature ID | Interface | Backend | Tier | Root | Restored at boot |
|---|---|---|---|---|:---:|:---:|
| Power mode | `power.profile` | power-profiles-daemon, else `platform_profile` (handler `acer-wmi`) | generic | stable | — / ✔︎ | |
| Charging mode (Standard or Limit to 80%) | `battery.charge_mode` | `charge_types` of `acer-wmi-battery` (Linux 7.4) | generic `ChargeTypes` | stable | ✔︎ | ✔︎ |
| Maximum fan speed | `fan.boost` | `pwm1_enable`, `pwm2_enable` of the hwmon device `acer` (Linux 6.19+) | Acer `TurboFans` | stable | ✔︎ | |
| Temperatures and fans | — | hwmon `acer` (shown as "Acer · CPU", "Acer · GPU fan") | generic | stable | | |
| Charging mode | `battery.charge_mode` | Linuwu-Sense `battery_limiter` | Acer `BatteryLimiter` | experimental | ✔︎ | |
| Maximum fan speed | `fan.boost` | Linuwu-Sense `fan_speed` | Acer `FanSpeed` | experimental | ✔︎ | |

## Power modes

`acer-wmi` always offers five modes. Laptux uses PredatorSense's names for them on Predator and Nitro laptops (a `[[device]]` in `devices.toml`):

| `platform_profile` | Acer's mode | In Laptux |
|---|---|---|
| `low-power` | Eco | "Eco" |
| `quiet` | Quiet | "Quiet" |
| `balanced` | Balanced | "Balanced" |
| `balanced-performance` | Performance | "Performance" |
| `performance` | Turbo | "Turbo" |

With power-profiles-daemon in between, Laptux shows its three profiles: power-saver selects Eco and is called "Eco", performance is "Turbo". The mode key cycles through the modes; with the module option `cycle_gaming_thermal_profile=0` it toggles Turbo instead.

## Battery health mode

`acer-wmi-battery` adds `charge_types` with `Standard` and `Long_Life` to the battery. Long_Life is Acer's battery health mode (Acer Care Center): the firmware stops charging at 80%. Laptux calls the choice "Limit to 80%" and restores it at boot like other charging modes. The firmware's battery calibration is not offered: it runs the battery from full to empty and back.

## Maximum fan speed

The hwmon device `acer` lives under the platform device: `/sys/devices/platform/acer-wmi/hwmon/hwmon<N>/`. On the models with fan control, `pwm1_enable` (CPU fan) and `pwm2_enable` (GPU fan) take:

| Value | Meaning | In Laptux |
|---|---|---|
| `0` | Turbo fan mode: full speed | "Maximum fan speed" on |
| `1` | Custom speed from `pwm1`/`pwm2` | Shown as an unknown state, never written |
| `2` | Automatic | "Maximum fan speed" off |

Laptux writes both fans. When they are in different modes, or one runs a custom speed set by another tool, the switch shows an unknown state. Custom speeds come with fan curves: roadmap packages PK-X07 (the fan curve service) and PK-X10 (Acer). The write manifest names only `pwm1_enable` and `pwm2_enable` under `/sys/devices/platform/acer-wmi/hwmon/`, so Laptux cannot change the fans of another chip. The switch is not restored at boot.

The hwmon channels have no labels in the driver, but the numbering is fixed: `temp1` CPU, `temp2` GPU, `temp3` a third sensor the driver calls "external temperature 2", `fan1` CPU fan, `fan2` GPU fan. The generic sensor list shows them as "Acer · CPU", "Acer · GPU", "Acer · 3", "Acer · CPU fan" and "Acer · GPU fan".

## Linuwu-Sense (experimental)

[Linuwu-Sense](https://github.com/0x7375646F/Linuwu-Sense) is a DKMS module that replaces `acer-wmi`: its installer blacklists the in-kernel module, and Linuwu-Sense takes over the `acer-wmi` platform device. Power modes (`platform_profile`, from the modes the firmware lists) and the `acer` sensors stay standard, without the mainline fan control. Its own files live in `/sys/devices/platform/acer-wmi/predator_sense/` or `.../nitro_sense/`; the README reaches them through `/sys/module/linuwu_sense/drivers/platform:acer-wmi/acer-wmi/`.

Laptux uses two of them, as **experimental** settings (SPEC.md §9): they appear only after you turn on Experimental features, carry a badge and are never restored at boot.

| File | Values | In Laptux |
|---|---|---|
| `battery_limiter` | `1` stops charging at 80%, `0` charges fully | Charging mode "Limit to 80%" or "Standard". Steps aside when the standard `charge_types` of `acer-wmi-battery` exists. |
| `fan_speed` | `CPU,GPU` in percent, `0` automatic | "Maximum fan speed": `100,100` or `0,0`. Other values (custom speeds) are an unknown state. Linuwu-Sense reports the values it last set, and keeps separate ones on battery and on AC power. |

Not used: `battery_calibration` (a full discharge), `usb_charging` (power for USB devices while the laptop is off, until the battery reaches 10, 20 or 30%: a different setting from Laptux's on/off switch), `lcd_override`, `boot_animation_sound`, `backlight_timeout`, `turbo_sense/turbo_state` and the four-zone keyboard colours (no Laptux setting yet). Diagnostics say when Linuwu-Sense is loaded and which of its settings need Experimental features.

**Div Acer Manager Max** (a GUI with the daemon `damx-daemon.service`) changes the same power modes, fan speeds and battery limiter through Linuwu-Sense. Laptux lists it among the [conflicting tools](generic.md#conflicts-with-other-tools); use one app at a time.

## Diagnostics

`support.checks()` warns, with a link to this page and on the dashboard, when a Predator or Nitro has neither `acer_wmi` nor `linuwu_sense` loaded. When the driver is loaded but registered no power modes, Diagnostics explains that the driver does not list the model.

## Per-model data: `devices.toml`

Same format as [Lenovo](lenovo.md#per-model-data-devicestoml). The file has the Predator and Nitro product lines and one `[[device]]` with Acer's names for the power modes on both lines.

## Fixtures and tests

| Fixture | Shows |
|---|---|
| `acer/nitro-5` | Nitro AN515-58 on Linux 7.4: power modes behind power-profiles-daemon, sensors, fan control, the battery health mode |
| `acer/predator-helios-16` | Predator PH16-72 with Linuwu-Sense instead of `acer-wmi`: the five power modes through `platform_profile`, sensors without fan control, the battery limiter and fan speed files |

Both are synthetic. `tests/test_acer.py` covers naming, Acer's names for the modes, the health mode, sensors, the maximum fan speed (helper, unknown states, one fan, manifest, capture), Linuwu-Sense (experimental only, the limiter stepping aside, both groups, manifest, diagnostics, capture) and the driver checks.

## Not implemented (yet)

- Custom fan speeds and curves: roadmap packages PK-X07 and PK-X10.
- Keyboard lighting: four-zone RGB through Linuwu-Sense, or a HID device on some 2025 and later models.
- USB charging while off, LCD overdrive and the boot animation of Linuwu-Sense.

## Checking a new machine

```bash
laptux report
cat /sys/class/dmi/id/sys_vendor /sys/class/dmi/id/product_name
grep . /sys/class/platform-profile/platform-profile-*/{name,choices}
ls /sys/devices/platform/acer-wmi/hwmon/*/
cat /sys/class/power_supply/BAT*/charge_types
ls /sys/devices/platform/acer-wmi/*_sense/ 2>/dev/null   # Linuwu-Sense
```
