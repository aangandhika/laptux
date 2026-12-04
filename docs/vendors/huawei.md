# Huawei and HONOR

The Huawei plugin lives in `laptux/vendors/huawei/`. It is used when the DMI `sys_vendor` is `HUAWEI` or `HONOR`: MateBook laptops and HONOR MagicBooks share the mainline **`huawei-wmi`** driver (Linux 5.5 and newer). The charge thresholds are standard battery attributes that the [generic backends](generic.md) handle; the plugin adds Fn Lock, naming and diagnostics.

**Support status: unverified.** The `huawei/matebook-14` and `huawei/magicbook-x16` fixtures are synthetic, and `docs/hardware/` has no report from a real Huawei or HONOR laptop yet. A [hardware report](https://github.com/aangandhika/laptux/issues/new?template=hardware_report.yml) from your model helps.

## Series and drivers

| Series | Driver | What Laptux offers |
|---|---|---|
| Huawei MateBook | `huawei-wmi` (mainline, Linux 5.5+) | Start/stop charge thresholds, Fn Lock |
| HONOR MagicBook | `huawei-wmi` (same WMI interface) | The same, where the firmware answers; the 2025 MagicBook X14/X16 are known to use the driver |

The driver binds to Huawei's WMI interface (GUID `ABBC0F5B-8EA1-11D1-A000-C90629100000`), not to DMI, and creates the platform device `huawei-wmi`. Thresholds and Fn Lock appear only when the firmware answers the driver's queries, so a model may have one, both or neither.

**How the laptop is named.** Some models put the marketing name in DMI `product_name` (`HUAWEI MateBook X`); others only a model code (`FLMH-XX` for the MateBook 14 2024, `GOH-X` for the HONOR MagicBook X16 2025) with the line in `product_family` (`HONOR MagicBook`). Laptux shows the name when there is one, otherwise the family with the code as machine type (`support.describe_device()`). The product line comes from the `[[series]]` keywords "matebook" and "magicbook" in `devices.toml`.

## Settings

| Setting | Feature ID | Interface | Backend | Tier | Root | Restored at boot |
|---|---|---|---|---|:---:|:---:|
| Start charging below | `battery.charge_start_threshold` | `power_supply/BAT0/charge_control_start_threshold` | generic | stable | ✔︎ | ✔︎ |
| Stop charging at | `battery.charge_end_threshold` | `power_supply/BAT0/charge_control_end_threshold` | generic | stable | ✔︎ | ✔︎ |
| Fn Lock | `keyboard.fn_lock` | `/sys/devices/platform/huawei-wmi/fn_lock_state` (`0`/`1`) | Huawei `HuaweiFnLock` | stable | ✔︎ | |
| Power mode | `power.profile` | power-profiles-daemon | generic | stable | | |

## Charge thresholds

`huawei-wmi` adds `charge_control_start_threshold` and `charge_control_end_threshold` to the battery through a battery hook, and `charge_control_thresholds` (`start end`) to its platform device. Laptux uses the battery attributes.

- The driver checks only that each value is between 0 and 100. It does not check that start is below stop, and writing one value keeps the other. Laptux checks start < stop itself and writes the two values in an order that keeps it true (`registry.write_order()`).
- `0` and `100` turn the protection off (`laptux threshold 0-100`). On `MACH-WX9` models the driver first resets both values, as their firmware needs.

## Fn Lock

`/sys/devices/platform/huawei-wmi/fn_lock_state` is `1` when Fn Lock is on and `0` when it is off. The driver reports `-1` when the firmware has no defined state; Laptux then hides the setting.

Newer models such as the MateBook 14 2024 (`FLMH-XX`) no longer answer the driver's WMI call. Since **Linux 7.3** the driver switches Fn Lock there through the ACPI methods `\GFRS` and `\SFRS`. On older kernels these models have no `fn_lock_state`, and the Diagnostics page says that Linux 7.3 is needed.

## Not available through this driver

- **Power modes:** `huawei-wmi` has no `platform_profile`. power-profiles-daemon still offers its profiles, which change the CPU's energy preference.
- **Keyboard backlight:** the embedded controller handles the backlight keys; the driver exposes no LED.
- **Other features of Huawei PC Manager and HONOR PC Manager:** Windows only. The driver reports the YOYO and camera keys as key presses.

## Diagnostics

`support.checks()` reports:

- **The huawei-wmi driver is not loaded**, with a link to this page (also on the dashboard).
- **This model does not offer charge thresholds to Linux**: the driver is loaded but the firmware did not answer.
- **Fn Lock on newer models needs Linux 7.3 or newer**: no `fn_lock_state` on an older kernel (also on the dashboard).

## Per-model data: `devices.toml`

Same format as [Lenovo](lenovo.md#per-model-data-devicestoml). Today the file has the MateBook and MagicBook product lines and no model entries.

## Fixtures and tests

| Fixture | Shows |
|---|---|
| `huawei/matebook-14` | MateBook 14 2024 (`FLMH-XX`) on Linux 7.3: start/stop thresholds, Fn Lock, power-profiles-daemon |
| `huawei/magicbook-x16` | HONOR MagicBook X16 2025 (`GOH-X`) on Linux 7.0: thresholds, no `fn_lock_state` (the Linux 7.3 hint) |

Both are synthetic. `tests/test_huawei.py` covers both brands' naming, the thresholds through the helper (order, "off", start ≥ stop refused), Fn Lock (read, write, the undefined state, the write manifest), the diagnostics and the capture.

## Checking a new machine

```bash
laptux report
cat /sys/class/dmi/id/sys_vendor /sys/class/dmi/id/product_name /sys/class/dmi/id/product_family
ls /sys/devices/platform/huawei-wmi/
cat /sys/class/power_supply/BAT*/charge_control_*_threshold
cat /sys/devices/platform/huawei-wmi/fn_lock_state
```
