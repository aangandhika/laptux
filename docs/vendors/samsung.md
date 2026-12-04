# Samsung

The Samsung plugin lives in `laptux/vendors/samsung/`. It is used when the DMI `sys_vendor` is `SAMSUNG ELECTRONICS CO., LTD.`, and it covers Galaxy Book laptops through the mainline **`samsung-galaxybook`** driver (Linux 6.15 and newer). Most settings use standard interfaces that the [generic backends](generic.md) already handle; the plugin adds Samsung's wording and the settings the driver exposes as firmware attributes.

**Support status: unverified.** The `samsung/galaxy-book4-ultra` fixture is synthetic, and `docs/hardware/` has no report from a real Galaxy Book yet. A [hardware report](https://github.com/aangandhika/laptux/issues/new?template=hardware_report.yml) from your model helps.

## Series and drivers

| Series | Driver | What Laptux offers |
|---|---|---|
| Galaxy Book2 and newer (ACPI device `SAM0426` to `SAM0430`) | `samsung-galaxybook` (mainline, Linux 6.15+) | Power modes, charge limit (stop only), keyboard backlight, USB charging while off, power on when the lid opens, blocking the camera and microphone |

The driver binds to Samsung's `SCAI` ACPI device, not to DMI, and probes every feature when it loads: a model only gets what its firmware answers to. Older Samsung laptops use the `samsung-laptop` driver, which Laptux does not support yet.

**How the laptop is named.** Galaxy Books put the model in DMI `product_family` (`Galaxy Book4 Ultra`) and the model code in `product_name` (`960XGL`). Laptux shows "Samsung Galaxy Book4 Ultra" with machine type 960XGL (`support.describe_device()`). The product line comes from the `[[series]]` keyword "galaxy book" in `devices.toml`.

## Settings

| Setting | Feature ID | Interface | Backend | Tier | Root | Restored at boot |
|---|---|---|---|---|:---:|:---:|
| Power mode | `power.profile` | power-profiles-daemon, else `platform_profile` | generic | stable | — / ✔︎ | |
| Stop charging at | `battery.charge_end_threshold` | `power_supply/BAT1/charge_control_end_threshold` | generic | stable | ✔︎ | ✔︎ |
| Keyboard backlight | `keyboard.backlight` | UPower, else LED `samsung-galaxybook::kbd_backlight` (levels 0–3) | generic | stable | — / ✔︎ | |
| Always-on USB | `usb.always_on` | firmware attribute `usb_charging` | Samsung `UsbCharging` | stable | ✔︎ | |
| Power on when opened | `power.on_lid_open` | firmware attribute `power_on_lid_open` | Samsung `PowerOnLidOpen` | stable | ✔︎ | |
| Block camera and microphone | `privacy.block_recording` | firmware attribute `block_recording` | Samsung `BlockRecording` | stable | ✔︎ | |

The firmware attributes live in `/sys/class/firmware-attributes/samsung-galaxybook/attributes/<name>/`. Each is an `enumeration` with `possible_values` `0;1`; `current_value` holds the setting. They are a standard kernel class, so they are `stable`, and the firmware keeps them itself, so Laptux never re-applies them at boot. The generic `FirmwareAttributeToggle` (`backends/generic/firmware_attributes.py`) reads and writes them only when the type and the possible values are exactly that.

## Samsung wording

| Feature | Samsung label | Generic label |
|---|---|---|
| `power.profile` = `low-power` | Silent | Quiet |
| `power.profile` = `quiet` | Quiet | Quiet |
| `power.profile` = `balanced` | Optimized | Balanced |
| `power.profile` = `performance` | High performance | Performance |
| `power.profile` | adds "Also switchable with Fn+F11." | |
| `keyboard.backlight` | adds "Fn+F9 changes it from the keyboard." | |
| `battery.charge_end_threshold` | "Samsung's Windows apps call this Battery Saver and use 50 to 90; 100 turns it off." | Percent |

The generic labels name both `low-power` and `quiet` "Quiet", so a Galaxy Book that offers both would show two "Quiet" buttons. Samsung's names keep them apart.

## Power mode

The driver maps Samsung's performance modes onto `platform_profile` per model: Silent → `low-power`, Quiet → `quiet`, Optimized → `balanced`, High performance → `performance`. Not every model has all four. Fn+F11 cycles through them, and Laptux picks up the change on its next refresh. The driver selects `balanced` when it loads, unless a mode was already set.

With power-profiles-daemon running (the default on GNOME), Laptux uses the daemon's three profiles instead, as on every laptop.

## Charge limit

Only a stop threshold: `charge_control_end_threshold`, 1 to 100. There is no start threshold, so the Battery page shows "Stop charging at" alone. `100` turns the limit off. To stay compatible with Samsung Settings on Windows, use 50, 60, 70, 80 or 90. Some models turn the limit off when they are given less than 30.

## Keyboard backlight

The LED `samsung-galaxybook::kbd_backlight` has levels 0 to 3. Fn+F9 cycles them inside the driver, which reports the change, so Laptux and GNOME follow the hotkey. Most Galaxy Books also switch the backlight off in bright light through their ambient light sensor; Linux cannot control that.

## Block camera and microphone

`block_recording` blocks the built-in camera and microphone for every app. Fn+F10 toggles it, and the input device "Samsung Galaxy Book Lens Cover" reports each change as a `SW_CAMERA_LENS_COVER` event. Laptux re-reads the value on every refresh, so the switch follows the hotkey.

## Diagnostics

`support.checks()` warns when a Galaxy Book has no `samsung-galaxybook` module loaded: it needs Linux 6.15 or newer. The warning also shows on the dashboard, with a link to this page.

## Per-model data: `devices.toml`

Same format as [Lenovo](lenovo.md#per-model-data-devicestoml). Today the file has the "Galaxy Book" product line and no model entries.

## Fixtures and tests

| Fixture | Shows |
|---|---|
| `samsung/galaxy-book4-ultra` | Every power mode the driver documents, the stop threshold, the keyboard backlight and the three firmware attributes (behind the `/sys/class` symlink, as in the kernel) |

The fixture is synthetic. `tests/test_samsung.py` covers the vendor match and naming, the generic backends with Samsung's wording, the firmware attributes (reading, writing through the helper, rejected values, other types or value lists, the write manifest), the CLI, the diagnostics and the capture.

## Not implemented (yet)

- "Dolby Atmos" speaker mode, "Outdoor Mode" and "Silent Mode" on models with `SAM0427`: the driver does not support them yet.
- The ambient light sensor's control over the keyboard backlight.
- Older Samsung laptops (`samsung-laptop`: battery life extender, performance level): a possible later package.

## Checking a new machine

```bash
laptux report
cat /sys/class/dmi/id/sys_vendor /sys/class/dmi/id/product_family /sys/class/dmi/id/product_name
ls /sys/bus/acpi/devices/ | grep -i '^SAM04'
cat /sys/firmware/acpi/platform_profile_choices
ls /sys/class/firmware-attributes/samsung-galaxybook/attributes/
cat /sys/class/power_supply/BAT1/charge_control_end_threshold
```
