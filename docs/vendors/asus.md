# ASUS

The ASUS plugin lives in `laptux/vendors/asus/`. It is used when the DMI `sys_vendor` is `ASUSTeK COMPUTER INC.`. ASUS laptops already have a strong Linux tool set from [asus-linux.org](https://asus-linux.org): the daemons **asusd** (asusctl, ROG Control Center) and **supergfxd** (supergfxctl). Laptux does not compete with them (SPEC.md §16):

- While they run, Laptux changes the charge limit and the power mode through asusd, and the GPU mode through supergfxd, over D-Bus.
- Without them, the mainline `asus-wmi` driver provides the charge limit, the power modes, the keyboard backlight and fan readings, which the [generic backends](generic.md) handle.

Everything else (keyboard lighting, fan curves, panel overdrive, mini-LED, power limits, the AniMe and Slash displays) stays with asusctl. Fan curves in Laptux, through asusd when it runs, are roadmap package PK-X04.

**Support status: unverified.** The `asus/rog-zephyrus-g14` and `asus/vivobook` fixtures are synthetic, and `docs/hardware/` has no report from a real ASUS laptop yet. A [hardware report](https://github.com/aangandhika/laptux/issues/new?template=hardware_report.yml) from your model helps.

**How the laptop is named.** ASUS repeats the board name in DMI `product_name` ("ROG Zephyrus G14 GA403UV_GA403UV", "Vivobook_ASUSLaptop X1502ZA_X1502ZA"). Laptux shows "ASUS ROG Zephyrus G14 GA403UV" and "ASUS Vivobook X1502ZA", with the board name (`GA403UV`) as machine type (`support.describe_device()`). ROG, TUF Gaming, Zenbook and Vivobook are product lines in `devices.toml`.

## Settings

| Setting | Feature ID | With asusd / supergfxd | Without them | Root | Restored at boot |
|---|---|---|---|:---:|:---:|
| Charge limit | `battery.charge_end_threshold` | asusd `ChargeControlEndThreshold` (20–100) | `charge_control_end_threshold` of `asus-wmi`, generic | — / ✔︎ | asusd / ✔︎ |
| Power mode | `power.profile` | asusd `PlatformProfile` | power-profiles-daemon, else `platform_profile` (handler `asus-wmi`), generic | — / ✔︎ | |
| GPU mode | `gpu.mode` | supergfxd `Mode`, `SetMode` | `prime-select` or `envycontrol`, generic | — / ✔︎ | supergfxd / |
| Keyboard backlight | `keyboard.backlight` | — | LED `asus::kbd_backlight`, generic | | |
| Temperatures and fans | — | — | hwmon `asus` (shown as "ASUS · cpu_fan", "ASUS · gpu_fan"), generic | | |

The D-Bus backends run as your user: asusd and supergfxd accept calls from members of the groups `adm`, `sudo`, `users` and `wheel` (their D-Bus policies), so no password is asked. They are not restored by Laptux at boot, because asusd writes its charge limit back when it starts and supergfxd keeps its mode.

## Through asusd

asusctl 6.1 (February 2025) and newer use the bus name `xyz.ljones.Asusd`; the plugin talks to the interface `xyz.ljones.Platform` at `/xyz/ljones` with `busctl`:

| Property | Type | Laptux |
|---|---|---|
| `ChargeControlEndThreshold` | `y`, 20–100 | "Stop charging at". asusd refuses limits below 20, so Laptux does too. |
| `PlatformProfile` | `u`: 0 balanced, 1 performance, 2 quiet, 3 low-power, 4 custom | Power mode. asusd also sets the energy preference it links to each mode. `custom` is shown when asusctl chose it, but not offered. |
| `PlatformProfileChoices` | `au` | The modes offered. |

asusctl 6.0.12 and older (bus name `org.asuslinux.Daemon`) are not supported: Laptux treats them like an asusd it cannot reach.

## Through supergfxd

supergfxctl 5 uses `org.supergfxctl.Daemon` at `/org/supergfxctl/Gfx`. `Supported()` lists the modes, `Mode()` reads the current one and `SetMode(u)` switches, answering what you have to do next:

| supergfxd mode | Laptux |
|---|---|
| Hybrid | "Hybrid (on demand)" |
| Integrated | "Integrated only" |
| NvidiaNoModeset | "Hybrid without modeset" |
| Vfio | "VFIO" |
| AsusEgpu | "External GPU" |
| AsusMuxDgpu | "Discrete GPU (MUX)": supergfxd only reports it; the MUX itself is switched in asusctl or the firmware |

| supergfxd's answer to `SetMode` | Laptux shows |
|---|---|
| log out | "Log out and back in to finish switching the GPU mode." |
| restart | "Restart the computer to finish switching the GPU mode." |
| switch to Integrated first | "Switch to Integrated first, then to this mode." |
| turn the eGPU off | "Turn the external GPU off first." |
| nothing | — |

## When Laptux cannot reach them

When asusd or supergfxd is running, or enabled to start at boot, but does not answer Laptux (asusctl older than 6.1, or your user is in none of the groups above), Laptux still leaves their settings to them: the setting shows no value and refuses changes with a hint, and Diagnostics and the dashboard explain why. The generic backends therefore never write a file one of the daemons owns, also at boot before the daemons start. Fix it by updating asusctl or adding your user to one of the groups (`sudo usermod -aG users $USER`, then log in again), or change the setting with asusctl.

The conflict list (see [generic.md](generic.md#conflicts-with-other-tools)) warns about asusd and supergfxd only for settings Laptux changes around them, for example on a non-ASUS laptop where asusd was installed by mistake.

## Diagnostics

`support.checks()`:

- warns, with a link to this page and on the dashboard, when a ROG or TUF laptop has no `asus_wmi` module loaded, and when asusd or supergfxd runs but does not answer;
- notes in Diagnostics which settings stay with asusctl while asusd runs, and that asusctl offers more ROG and TUF settings when it is not installed.

## Per-model data: `devices.toml`

Same format as [Lenovo](lenovo.md#per-model-data-devicestoml). The file has the ROG, TUF Gaming, Zenbook and Vivobook product lines and no model entries.

## Fixtures and tests

| Fixture | Shows |
|---|---|
| `asus/rog-zephyrus-g14` | ROG Zephyrus G14 GA403UV with asusd and supergfxd answering (in the demo store, as `busctl` would print them) next to power-profiles-daemon |
| `asus/vivobook` | Vivobook 15 X1502ZA without the daemons: charge limit, power modes and keyboard backlight through the generic backends |

Both are synthetic. `tests/test_asus.py` covers naming, the `busctl` output parsing, the three D-Bus backends (no root, no sysfs writes, not persistent, the GPU switch's answer), daemons that do not answer (also only enabled, at boot), the conflict list and the diagnostics.

## Not implemented (yet)

- The `asus-armoury` firmware attributes (panel overdrive, mini-LED, GPU MUX, power limits; Linux 6.19+): read-only in the BIOS settings viewer of PK-X01 at most, changes stay with asusctl.
- Keyboard lighting (Aura), the AniMe and Slash displays: asusctl.
- Fan curves: asusctl for now; roadmap package PK-X04.

## Checking a new machine

```bash
laptux report
cat /sys/class/dmi/id/sys_vendor /sys/class/dmi/id/product_name /sys/class/dmi/id/board_name
cat /sys/class/power_supply/BAT*/charge_control_end_threshold /sys/firmware/acpi/platform_profile_choices
systemctl is-active asusd supergfxd
busctl --system get-property xyz.ljones.Asusd /xyz/ljones xyz.ljones.Platform Version
busctl --system call org.supergfxctl.Daemon /org/supergfxctl/Gfx org.supergfxctl.Daemon Supported
```
