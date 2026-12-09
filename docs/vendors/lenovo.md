# Lenovo

The Lenovo plugin lives in `laptux/vendors/lenovo/`. It is used when the DMI `sys_vendor` is `LENOVO`, and it only adds what the standard interfaces of the [generic backends](generic.md) do not cover. Everything here uses mainline kernel drivers: `ideapad_laptop`, `thinkpad_acpi` and `lenovo-wmi-gamezone`. Laptux loads no extra modules, never calls `acpi_call` and has no hard-coded ACPI paths.

**Support status:** the IdeaPad Gaming 3 15ACH6 is **verified** ([docs/hardware/lenovo.md](../hardware/lenovo.md), with the recorded fixture `ideapad-gaming-3-real`). Other Lenovo models are unverified: their fixtures are synthetic. A [hardware report](https://github.com/aangandhika/laptux/issues/new?template=hardware_report.yml) from your model helps.

## Series and drivers

| Series | Driver | What Laptux offers |
|---|---|---|
| IdeaPad, IdeaPad Gaming, Yoga, ThinkBook, LOQ | `ideapad_laptop` | Conservation mode, Rapid Charge (if the firmware reports it), power modes, Fn Lock, Always-on USB, camera, fan mode (older models), touchpad (EC), keyboard backlight |
| Legion | `ideapad_laptop`, `lenovo-wmi-gamezone` | The same, plus the Gamezone power modes |
| ThinkPad | `thinkpad_acpi` | Start/stop thresholds, charge behaviour, power modes, keyboard backlight |

The product line comes from the `[[series]]` rules in `devices.toml`, which look for a keyword in the DMI `product_version` and `product_family`.

**How the laptop is named.** Lenovo puts the marketing name in DMI `product_version` (`IdeaPad Gaming 3 15ACH6`) and the machine type in `product_name` (`82K2`). Laptux shows "Lenovo IdeaPad Gaming 3 15ACH6 (82K2)". `support.describe_device()` does this.

## Settings

| Setting | Feature ID | Interface | Backend | Root | Restored at boot |
|---|---|---|---|:---:|:---:|
| Conservation mode, Rapid Charge | `battery.charge_mode` | `power_supply/BAT*/charge_types`, else `VPC2004:*/conservation_mode` | generic `ChargeTypes`, else Lenovo `IdeapadConservationLegacy` | ✔︎ | ✔︎ |
| Start/stop thresholds (ThinkPad) | `battery.charge_start_threshold`, `battery.charge_end_threshold` | `power_supply/BAT*/charge_control_*_threshold` | generic | ✔︎ | ✔︎ |
| Charge behaviour (ThinkPad) | `battery.charge_behaviour` | `power_supply/BAT*/charge_behaviour` | generic | ✔︎ | |
| Power mode | `power.profile` | power-profiles-daemon, else `platform_profile` | generic | — / ✔︎ | |
| GPU mode | `gpu.mode` | `prime-select`, else `envycontrol` | generic | ✔︎ | |
| Fn Lock | `keyboard.fn_lock` | `VPC2004:*/fn_lock` | Lenovo `FnLock` | ✔︎ | |
| Keyboard backlight | `keyboard.backlight` | UPower, else `platform::kbd_backlight` or `tpacpi::kbd_backlight` | generic | — / ✔︎ | |
| Touchpad | `input.touchpad` | `VPC2004:*/touchpad`, else GNOME settings | Lenovo `TouchpadEC`, else generic | ✔︎ / — | |
| Always-on USB | `usb.always_on` | `VPC2004:*/usb_charging` | Lenovo `AlwaysOnUsb` | ✔︎ | ✔︎ |
| Camera | `camera.power` | `VPC2004:*/camera_power` | Lenovo `CameraPower` | ✔︎ | |
| Microphone mute | `audio.mic_mute` | PipeWire or PulseAudio | generic | | |
| Fan mode | `fan.mode` | `VPC2004:*/fan_mode` | Lenovo `FanMode` | ✔︎ | |

These are the settings listed in `docs/AUDIT.md` §5. `tests/test_lenovo_parity.py` checks each of them on the fixtures: the backend, the two right-hand columns, the value read, where a write lands (through the helper when root is needed) and the CLI shortcut.

## Battery charging

### `charge_types` (preferred, Linux 6.17+)

`/sys/class/power_supply/BAT*/charge_types` lists the supported modes, with the active one in brackets:

```
$ cat /sys/class/power_supply/BAT0/charge_types
Fast Standard [Long_Life]
```

| Token | Value in Laptux | Name on a Lenovo | Name on other brands |
|---|---|---|---|
| `Standard` | `standard` | Standard | Standard |
| `Long_Life` | `conservation` | Conservation mode | Long life |
| `Fast` | `rapid` | Rapid Charge | Fast charging |

- The `ideapad_laptop` driver adds this attribute to the battery since Linux 6.17. It talks to the ACPI `GBMD`/`SBMC` methods of the `VPC2004` device.
- `Fast` (Rapid Charge) exists since Linux 6.19, and only when the firmware reports support (GBMD bit 17).
- The driver keeps Rapid Charge and Conservation mode mutually exclusive, as Lenovo Vantage does.
- Conservation mode is kept by the firmware while the laptop is off. On Windows it has to be turned off before shutting down to charge to 100 %; Laptux can do that by itself at every shut down and turn it on again at the next start: [Charge to full while off](generic.md#charge-to-full-while-off).

### `conservation_mode` (legacy, Linux 4.14+)

`/sys/bus/platform/devices/VPC2004:*/conservation_mode` takes `0` or `1`. It is deprecated in favour of `charge_types`: the Lenovo backend steps aside when `charge_types` exists, even though vendor backends are tried first. There is no Rapid Charge on this interface.

### ThinkPad

`thinkpad_acpi` provides the standard start/stop thresholds and `charge_behaviour` (`[auto] inhibit-charge force-discharge`). The generic backends handle both; see [generic.md](generic.md#battery-charging).

## Lenovo wording

Feature IDs are vendor-neutral. The plugin's `LABELS` give them Lenovo's names, as in Lenovo Vantage:

| Feature | Lenovo label | Generic label |
|---|---|---|
| `battery.charge_mode` = `conservation` | Conservation mode | Long life |
| `battery.charge_mode` = `rapid` | Rapid Charge | Fast charging |
| `power.profile` | adds "Also switchable with Fn+Q on many IdeaPad, Legion and LOQ models." | |
| `keyboard.backlight` | adds "Fn+Space changes it from the keyboard." | |

The CLI shortcuts `conservation` and `rapid` keep their names on every brand.

## Power mode

`platform_profile` comes from different drivers depending on the model:

- **IdeaPad, Yoga, ThinkBook, LOQ, older Legion:** the DYTC interface of `ideapad_laptop`, usually `low-power balanced performance`.
- **ThinkPad:** `thinkpad_acpi`, also `low-power balanced performance`.
- **Legion and other "Gaming Series" models:** `lenovo-wmi-gamezone` offers `low-power`, `balanced`, `performance`, `max-power` (Extreme Mode, only on newer models whose firmware enables it) and `custom`.

**`custom` is shown, never offered.** On Gamezone, `custom` is the hardware mode in which the power limits and fan curves of `lenovo-wmi-other` apply. Tools that tune those limits select it through `/sys/class/platform-profile/*/profile`. The kernel refuses `custom` on `/sys/firmware/acpi/platform_profile` (see `drivers/acpi/platform_profile.c`), and also reports `custom` there when two drivers are in different modes. Laptux does not tune power limits, so it leaves `custom` out of the choices. When another tool has selected it, Laptux shows "Current mode: Custom" with no button pressed.

Fn+Q changes the same firmware state, and the app picks that up on its next refresh.

## IdeaPad attributes (`/sys/bus/platform/devices/VPC2004:*/`)

| Attribute | Setting | Notes |
|---|---|---|
| `fn_lock` | Fn Lock | same as Fn+Esc |
| `usb_charging` | Always-on USB | Linux 5.12+ |
| `camera_power` | Camera | only on models with an EC-controlled camera |
| `fan_mode` | Fan mode | older models; `0` super silent, `1` standard, `2` dust cleaning, `4` efficient thermal dissipation. `133` is read back as super silent. |
| `touchpad` | Touchpad (EC) | only where the EC switches the touchpad (`ideapad_laptop.touchpad_ctrl_via_ec`) |
| `conservation_mode` | Conservation mode | legacy, see above |

The keyboard backlight is the LED `platform::kbd_backlight` (`tpacpi::kbd_backlight` on ThinkPad). UPower's `KbdBacklight` D-Bus interface is used when available, so no root is needed.

## Diagnostics

Besides the generic checks, `laptux doctor` and the Diagnostics page show these Lenovo hints (`support.checks()`):

- **Rapid Charge is missing:** it needs Linux 6.19 or newer, or the model does not report it.
- **Legacy interface:** the laptop still uses `conservation_mode`; Linux 6.17 and newer use `charge_types`.
- **No charge control:** `ideapad_laptop` or `thinkpad_acpi` is not loaded (with the `modprobe` command), or the firmware does not offer Conservation mode to Linux.
- **Legion and LOQ:** custom fan curves are not managed here; see LenovoLegionLinux.
- **Model notes** from `devices.toml`, under "About the …".

The kernel modules listed in `laptux report` come from `MODULES` in `support.py`.

## Per-model data: `devices.toml`

`laptux/vendors/lenovo/devices.toml` describes models without Python code. The format is documented in `laptux/core/devices.py`:

```toml
[[device]]
name = "IdeaPad Gaming 3 15ACH6"
match = { product_version = "IdeaPad Gaming 3 15ACH6" }   # also product_name, product_family, board_name
notes = ["Shown in diagnostics and reports."]               # translated
disable = ["fan.mode"]                                        # hide features that misbehave on this model
[device.labels."power.profile"]
subtitle = "Wording for this model only."
```

Patterns are shell-style globs, compared without case. An unknown match field is an error, so a typo cannot match every laptop.

Add a model only with what you verified on the laptop itself, and say how in the pull request. Today the file has one model:

| Model | Note |
|---|---|
| IdeaPad Gaming 3 15ACH6 (82K2) | No MUX switch: the built-in screen always runs on the integrated GPU. The GPU mode only decides when the NVIDIA GPU may start. |

## Fixtures and tests

| Fixture | Shows |
|---|---|
| `lenovo/ideapad-gaming-3` | `charge_types` with Rapid Charge (Linux 7.0), power-profiles-daemon, GPU mode, the MUX note |
| `lenovo/ideapad-legacy` | `conservation_mode` only (Linux 6.8), `fan_mode`, `camera_power`, `platform_profile` |
| `lenovo/legion-5` | `charge_types` next to the legacy switch, the Gamezone power modes |
| `lenovo/thinkpad-t14` | start/stop thresholds, `charge_behaviour`, `tpacpi::kbd_backlight` |

All four are synthetic (`synthetic = true`). Tests: `tests/test_lenovo.py` (naming, `devices.toml`, diagnostics) and `tests/test_lenovo_parity.py` (every audited setting).

## Not implemented (yet)

- **Custom fan curves and power limits on Legion/LOQ.** Use [LenovoLegionLinux](https://github.com/johnfanv2/LenovoLegionLinux) for now. A backend for the mainline `lenovo-wmi-other` firmware-attributes interface would be a great contribution. Fan curves through its `fanX_target` are roadmap package PK-X09, ThinkPad fan curves PK-X11.
- **Display overdrive, RGB keyboards, Legion "Hybrid mode" (MUX switch).** These need model-specific WMI drivers.
- **Dolby Audio, "Smart Noise Cancellation".** Windows-only software features.

## Checking a new machine

```bash
laptux report
ls /sys/bus/platform/devices/VPC2004:*/
cat /sys/class/power_supply/BAT*/charge_types
cat /sys/firmware/acpi/platform_profile_choices
ls /sys/class/platform-profile/ && cat /sys/class/platform-profile/*/name
```
