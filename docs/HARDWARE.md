# Hardware interfaces

Lenovo Control only uses interfaces provided by mainline Linux and standard desktop services. This page lists them so contributors know where each setting comes from and what to check on a new machine.

## Battery charging

### `charge_types` (preferred, Linux 6.17+)

`/sys/class/power_supply/BAT*/charge_types` lists the supported modes with the active one in brackets:

```
$ cat /sys/class/power_supply/BAT0/charge_types
Fast Standard [Long_Life]
```

| Token | Meaning in Lenovo Control | Lenovo Vantage name |
|---|---|---|
| `Standard` | `standard` | (both toggles off) |
| `Long_Life` | `conservation` | Conservation mode |
| `Fast` | `rapid` | Rapid Charge |

* The `ideapad_laptop` driver adds this attribute to the battery since Linux 6.17. It talks to the ACPI `GBMD`/`SBMC` methods of the `VPC2004` device.
* `Fast` (Rapid Charge) exists since Linux 6.19, and only when the firmware reports support (GBMD bit 17).
* The driver keeps Rapid Charge and Conservation mode mutually exclusive, like Vantage.
* Other vendors (Dell, and Lenovo WMI drivers) use the same attribute with tokens such as `Adaptive`, `Custom` or `Trickle`. They are shown as-is.

### `conservation_mode` (legacy, Linux 4.14+)

`/sys/bus/platform/devices/VPC2004:*/conservation_mode` takes `0` or `1`. It is deprecated in favour of `charge_types` and only used when `charge_types` is missing. There is no Rapid Charge on this interface.

### Thresholds (ThinkPad and others)

`/sys/class/power_supply/BAT*/charge_control_start_threshold` and `charge_control_end_threshold` (older names: `charge_start_threshold`, `charge_stop_threshold`). The kernel rejects `start >= end`, so the two writes are ordered depending on the new values. Some laptops (many ASUS models) only have the end threshold.

### `charge_behaviour` (ThinkPad)

`[auto] inhibit-charge force-discharge`. Treated as a temporary override and never re-applied at boot.

## Power mode

1. **power-profiles-daemon or tuned-ppd over D-Bus** (`org.freedesktop.UPower.PowerProfiles`, or the older `net.hadess.PowerProfiles`). No root needed, and it stays in sync with GNOME/KDE. The daemon maps its three profiles onto the firmware.
2. **`/sys/firmware/acpi/platform_profile`** with `platform_profile_choices`, used when no daemon is running. On IdeaPad/Legion this is the DYTC interface of `ideapad_laptop`. Newer Legion/LOQ models may use `lenovo-wmi-gamezone`, which can also offer `custom` and `max-power`.

Fn+Q changes the same firmware state, and the app picks that up on its next refresh (every 3 seconds).

## IdeaPad attributes (`/sys/bus/platform/devices/VPC2004:*/`)

| Attribute | Setting | Notes |
|---|---|---|
| `fn_lock` | Fn Lock | same as Fn+Esc |
| `usb_charging` | Always-on USB | Linux 5.12+ |
| `camera_power` | Camera | only on models with an EC-controlled camera |
| `fan_mode` | Fan mode | older models; `133` is read back as super silent |
| `touchpad` | Touchpad (EC) | only with `ideapad_laptop.touchpad_ctrl_via_ec=1` |

The keyboard backlight is the LED `platform::kbd_backlight` (`tpacpi::kbd_backlight` on ThinkPad). It is changed through UPower's `KbdBacklight` D-Bus interface when available, so no root is needed.

## Graphics

GPUs are found by PCI class (`0x0300`, `0x0302`, `0x0380`). The sleeping/active state comes from `power/runtime_status` and `power_state`. Reading these never wakes a sleeping GPU. `nvidia-smi` would, so telemetry is only queried when the NVIDIA GPU is already active.

GPU mode uses `prime-select` (Ubuntu's `nvidia-prime`) or `envycontrol`. Laptops without a MUX switch, such as the IdeaPad Gaming 3, cannot route the internal display to the NVIDIA GPU. "NVIDIA always on" there means rendering on the NVIDIA GPU through PRIME.

## Not implemented (yet)

* **Custom fan curves and power limits on Legion/LOQ.** Use [LenovoLegionLinux](https://github.com/johnfanv2/LenovoLegionLinux) for now. A backend for the mainline `lenovo-wmi-other` firmware-attributes interface would be a great contribution.
* **Display overdrive, RGB keyboards, Legion "Hybrid mode" (MUX switch).** These need model-specific WMI drivers.
* **Dolby Audio, "Smart Noise Cancellation".** Windows-only software features.

## Checking a new machine

```bash
lenovoctl doctor --report
ls /sys/bus/platform/devices/VPC2004:*/
cat /sys/class/power_supply/BAT*/charge_types
cat /sys/firmware/acpi/platform_profile_choices
```
