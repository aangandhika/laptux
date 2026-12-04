# Dell

The Dell plugin lives in `laptux/vendors/dell/`. It is used when the DMI `sys_vendor` is `Dell Inc.` or `Alienware`. It covers Alienware and Dell G gaming laptops through the mainline **`alienware-wmi`** driver, which speaks the same firmware interface as Alienware Command Center (AWCC). Power modes (with G-Mode), temperatures and fan speeds use standard interfaces that the [generic backends](generic.md) handle. The plugin adds a fan boost for the CPU and GPU fans, naming and a driver check. On other Dell laptops the battery charging modes of `dell-laptop` work through the generic backends as well. On the business lines (Latitude, Precision, OptiPlex) Laptux shows the BIOS settings of `dell-wmi-sysman`, read-only (see below).

**Support status: unverified.** The `dell/alienware-m16` and `dell/g15` fixtures are synthetic, and `docs/hardware/` has no report from a real Dell laptop yet. A [hardware report](https://github.com/aangandhika/laptux/issues/new?template=hardware_report.yml) from your model helps.

## Which laptops the driver knows

`alienware-wmi` loads on every Dell with the WMAX firmware interface, but it offers power modes and fans only on the models in its table (`awcc_dmi_table`, matched by a part of DMI `product_name`):

| Kernel | Models |
|---|---|
| 6.16 | Fans, temperatures and fan boost appear. Models are listed one by one, for example `Dell G15 5511` or `Alienware m16 R1`. |
| 6.18 | Whole product lines: Alienware m15, m16, m17, m18, x15, x17, Area-51m, 16 Aurora; Dell G15, G16, G3, G5. The change was also sent to the stable kernel series. |
| 6.19 | Alienware x16, 16X Aurora, 16 Area-51, 18 Area-51. |
| 7.0 | G-Mode on the Alienware m18. |

On other models the driver registers neither power modes nor fans, and Laptux says so in Diagnostics. The driver has module options for testing (`force_platform_profile=1`, `force_hwmon=1`, `force_gmode=1`, see the kernel's admin guide); Laptux never sets them.

**How the laptop is named.** Alienware laptops report `Alienware` as vendor and a product name such as "Alienware m16 R1". Dell G laptops report `Dell Inc.` and "Dell G15 5530", or "G3 3590" without the brand, which Laptux shows as "Dell G3 3590" (`support.describe_device()`). Alienware and Dell G are product lines in `devices.toml`. Dell's DMI fields have no machine type worth showing.

## Settings

| Setting | Feature ID | Interface | Backend | Tier | Root | Restored at boot |
|---|---|---|---|---|:---:|:---:|
| Power mode | `power.profile` | power-profiles-daemon, else `platform_profile` (handler `alienware-wmi`) | generic | stable | — / ✔︎ | |
| CPU fan boost | `fan.cpu_boost` | `fan<N>_boost` of the hwmon device `alienware_wmi`, every fan labelled CPU | Dell `CpuFanBoost` | stable | ✔︎ | |
| GPU fan boost | `fan.gpu_boost` | the same, every fan labelled GPU | Dell `GpuFanBoost` | stable | ✔︎ | |
| Charging mode, start and stop thresholds | `battery.charge_mode`, `battery.charge_*_threshold` | `charge_types` and thresholds of `dell-laptop` (Linux 6.12+), where the firmware offers them | generic | stable | ✔︎ | ✔︎ |
| Temperatures and fans | — | hwmon (`alienware_wmi`, shown as "Dell · CPU", "Dell · CPU Fan") | generic | stable | | |

## Power modes and G-Mode

The firmware lists its thermal profiles, either the newer set (USTT: low power, cool, quiet, balanced, balanced performance, performance) or the older one (quiet, balanced, balanced performance, performance), never both. `alienware-wmi` maps them to `platform_profile`:

| Firmware profile | `platform_profile` | In Laptux |
|---|---|---|
| Low Power | `low-power` | "Low power", or "Quiet" when the firmware has no quiet profile |
| Quiet | `quiet` | "Quiet" |
| Cool | `cool` | "Cool" |
| Balanced | `balanced` | "Balanced" |
| Balanced Performance | `balanced-performance` | "Balanced performance" |
| Performance, or G-Mode | `performance` | "Performance", or "G-Mode" on the models below |
| Custom | `custom` | Shown as the current mode when another tool chose it; not offered |

**G-Mode.** On the Dell G15, G16, G3 and G5 and on the Alienware m16 R1 (Intel), m18 (Linux 7.0+), x16, 16 Aurora, 16X Aurora, 16 Area-51 and 18 Area-51, choosing `performance` switches to the G-Mode thermal profile and turns on Game Shift; any other mode turns it off. The G key on Dell G laptops changes Game Shift as well. Laptux calls that choice "G-Mode" on these models (a `[[device]]` in `devices.toml`), also when power-profiles-daemon is in between. The Alienware m16 R1 AMD has no G-Mode: its G-Mode had a lower power limit than plain performance, so the driver dropped it in June 2025.

**Custom.** The driver always adds `custom`. Writing it to `/sys/firmware/acpi/platform_profile`, which Laptux uses, is refused by the kernel; only the class interface takes it. To choose it yourself, find the handler named `alienware-wmi` and write to its `profile`:

```bash
grep -l alienware-wmi /sys/class/platform-profile/platform-profile-*/name
echo custom | sudo tee /sys/class/platform-profile/platform-profile-0/profile   # the number from the line above
```

## Fan boost

The hwmon device `alienware_wmi` lives under the driver's WMI device, `/sys/bus/wmi/devices/A70591CE-A997-11DA-B012-B622A1EF5492*/hwmon/hwmon<N>/` (the GUID names the WMAX interface and is the same on every model). Each fan has `fan<N>_boost`, 0 to 255, and the firmware then runs it at about

```
speed = base + boost / 255 × (maximum − base)
```

so 0 keeps the firmware's own fan curve and 255 is full speed. The fan never runs slower than the firmware wants.

Laptux shows the boost in percent (100 % = 255), one setting per fan role, because the number of fans differs per model (SPEC.md §9):

- **CPU fan boost** (`fan.cpu_boost`) covers every fan labelled `CPU Fan` (Linux 6.17+) or `Processor Fan` (6.16).
- **GPU fan boost** (`fan.gpu_boost`) covers every fan labelled `GPU Fan` or `Video Fan`.

Fans of one role get the same value. When another tool set them apart, Laptux shows the highest. Fans with other labels (`Shared Fan`, `Mid Fan`, `Unknown Fan`, ...) are never changed. Both settings are on the Devices page under Cooling: set them, or pick a preset, then press Apply (one password prompt). From the command line: `laptux set fan.cpu_boost 50`.

The driver keeps the boost across suspend, but a restart starts from 0, and Laptux does not restore it at boot. The write manifest names only `fan1_boost` to `fan6_boost` of that WMI device and accepts 0 to 100. Some models follow the boost reliably only in the `custom` power mode (kernel documentation); see above how to choose it.

## Battery charging (`dell-laptop`)

Since Linux 6.12 `dell-laptop` offers Dell's battery charge settings through the standard power supply attributes, where the firmware has them: `charge_types` with Trickle, Fast, Standard, Adaptive and Custom (Laptux: Trickle, Fast charging, Standard, Adaptive, Custom), and start and stop thresholds for Custom. The [generic backends](generic.md) handle them on every Dell laptop.

## Diagnostics

`support.checks()` warns, with a link to this page and on the dashboard, when an Alienware or Dell G laptop has no `alienware_wmi` module loaded. When the module is loaded but registered neither power modes nor fans, Diagnostics explains that the driver does not list the model.

## Per-model data: `devices.toml`

Same format as [Lenovo](lenovo.md#per-model-data-devicestoml). The file has the Alienware and Dell G product lines and one `[[device]]` that names the performance mode "G-Mode" on the models with G-Mode; its `match` lists several `product_name` patterns.

## Fixtures and tests

| Fixture | Shows |
|---|---|
| `dell/alienware-m16` | Alienware m16 R1: the newer profile set with low power and quiet through `platform_profile`, G-Mode, four fans (two CPU, two GPU) with boost |
| `dell/g15` | Dell G15 5530: G-Mode behind power-profiles-daemon, two fans with boost, the charging modes of `dell-laptop` |

Both are synthetic. `tests/test_dell.py` covers naming, the G-Mode models, the power modes, sensors and charging through the generic backends, the fan boost (one setting per role, the helper, values outside 0–100, the manifest, fans that disagree, the fan labels of Linux 6.16, capture) and the diagnostics.

## Not implemented (yet)

- Choosing the Custom power mode from Laptux.
- Fan curves: `alienware-wmi` has no curve interface, only the boost above ([research](../research/fan-curves.md)).
- Keyboard and logo lighting (AlienFX): a USB controller on most models, not a kernel interface Laptux uses.
- Overclocking and the driver's debugfs files.
- Changing BIOS settings, and reading root-only BIOS values without `sudo`.

## Business models: BIOS settings

Latitude, Precision and OptiPlex models expose their BIOS settings through `dell-wmi-sysman` at `/sys/class/firmware-attributes/dell-wmi-sysman/`. Laptux shows them **read-only** in `laptux bios` and on the BIOS settings page ([generic viewer](generic.md#bios-settings-viewer)), sorted into groups: battery and power (`PrimaryBattChargeCfg`, `CustomChargeStart`, `CustomChargeStop`, `AdvBatteryChargeCfg`, `AcPwrRcvry`, `BlockSleep`), ports and devices (`KbdBacklightTimeoutAc`, `UsbPowerShare`), network (`WakeOnLan`), security (`SecureBoot`, `TpmSecurity`) and virtualization.

What is specific to Dell:

- Names are short (`PrimaryBattChargeCfg`); Laptux shows `display_name` ("Primary Battery Charge Configuration") with the name below it.
- Some value names are abbreviations. The plugin's `BIOS_SETTINGS` gives them words: `PrimAcUse` is "Primarily AC use", the `WakeOnLan` values "LAN only", "LAN with PXE boot", "WLAN only", "LAN or WLAN", `AcPwrRcvry`'s `Last` "Last state". Other values show as Dell names them.
- **Only root can read the current values** (`current_value` is mode 0600 for every type). As a user Laptux shows names, options, ranges and the default value, and says how many values are hidden; `sudo laptux bios` shows them all. Reading them through the helper would need its own polkit action, because the helper's prompt says "change"; that is left for later.
- The asset tag (`Asset`) is skipped, and `authentication/` is never read.
- `dell_modifier` and `dell_value_modifier` (rules such as `[SuppressIfNot:PrimaryBattChargeCfg=Custom]`) are not shown yet.

The battery charge configuration is also a setting you can change: `dell-laptop` (Linux 6.12+) offers the same charge modes as `charge_types`, and the start/stop thresholds, which the [generic backends](generic.md) handle (see Battery charging above). The `dell/latitude-7440` fixture (synthetic) has both, with the BIOS values as root reads them.

## Checking a new machine

```bash
laptux report
cat /sys/class/dmi/id/sys_vendor /sys/class/dmi/id/product_name
grep . /sys/class/platform-profile/platform-profile-*/{name,choices}
ls /sys/bus/wmi/devices/A70591CE-A997-11DA-B012-B622A1EF5492*/hwmon/*/
grep . /sys/bus/wmi/devices/A70591CE-A997-11DA-B012-B622A1EF5492*/hwmon/*/fan*_{label,boost}
```
