# ASUS

The ASUS plugin lives in `laptux/vendors/asus/`. It is used when the DMI `sys_vendor` is `ASUSTeK COMPUTER INC.`. ASUS laptops already have a strong Linux tool set from [asus-linux.org](https://asus-linux.org): the daemons **asusd** (asusctl, ROG Control Center) and **supergfxd** (supergfxctl). Laptux does not compete with them (SPEC.md §16):

- While they run, Laptux changes the charge limit, the power mode and the fan curves through asusd, and the GPU mode through supergfxd, over D-Bus.
- Without them, the mainline `asus-wmi` driver provides the charge limit, the power modes, the keyboard backlight and fan readings, which the [generic backends](generic.md) handle, and the fan curves of ROG and TUF laptops, which the plugin writes through the helper.

Everything else (keyboard lighting, panel overdrive, mini-LED, power limits, the AniMe and Slash displays) stays with asusctl.

**Support status: unverified.** The `asus/rog-zephyrus-g14`, `asus/tuf-gaming-a15` and `asus/vivobook` fixtures are synthetic. The first report from a real ASUS laptop, a Vivobook 16 V3607VU on Omarchy (16 December 2026), is one screenshot: Laptux named the laptop and read its charge limit, power mode, keyboard backlight and GPU state, but no setting was seen being changed ([docs/hardware/asus.md](../hardware/asus.md)). A [hardware report](https://github.com/aangandhika/laptux/issues/new?template=hardware_report.yml) from your model helps.

**How the laptop is named.** ASUS repeats the board name in DMI `product_name` ("ROG Zephyrus G14 GA403UV_GA403UV", "Vivobook_ASUSLaptop X1502ZA_X1502ZA"). Laptux shows "ASUS ROG Zephyrus G14 GA403UV" and "ASUS Vivobook X1502ZA", with the board name (`GA403UV`) as machine type (`support.describe_device()`). ROG, TUF Gaming, Zenbook and Vivobook are product lines in `devices.toml`.

## Settings

| Setting | Feature ID | With asusd / supergfxd | Without them | Root | Restored at boot |
|---|---|---|---|:---:|:---:|
| Charge limit | `battery.charge_end_threshold` | asusd `ChargeControlEndThreshold` (20–100) | `charge_control_end_threshold` of `asus-wmi`, generic | — / ✔︎ | asusd / ✔︎ |
| Power mode | `power.profile` | asusd `PlatformProfile` | power-profiles-daemon, else `platform_profile` (handler `asus-wmi`), generic | — / ✔︎ | |
| GPU mode | `gpu.mode` | supergfxd `Mode`, `SetMode` | `prime-select` or `envycontrol`, generic | — / ✔︎ | supergfxd / |
| Fan curves (CPU, GPU, middle fan) | `fan.cpu_curve`, `fan.gpu_curve`, `fan.mid_curve` | asusd `FanCurveData`, `SetFanCurve`, for the current power mode | hwmon `asus_custom_fan_curve` of `asus-wmi`, ASUS plugin ([below](#fan-curves)) | — / ✔︎ | asusd / ✔︎ |
| Keyboard backlight | `keyboard.backlight` | — | LED `asus::kbd_backlight`, generic | | |
| Temperatures and fans | — | — | hwmon `asus` (shown as "ASUS · cpu_fan", "ASUS · gpu_fan"), generic | | |

The D-Bus backends run as your user: asusd and supergfxd accept calls from members of the groups `adm`, `sudo`, `users` and `wheel` (their D-Bus policies), so no password is asked. They are not restored by Laptux at boot, because asusd writes its charge limit and fan curves back when it starts and supergfxd keeps its mode.

## Fan curves

On ROG and TUF laptops whose firmware takes custom curves, `asus-wmi` registers the hwmon device `asus_custom_fan_curve` under `/sys/devices/platform/asus-nb-wmi/`. Each fan (1 CPU, 2 GPU, 3 the middle fan of some models) has eight points: a temperature in °C and a speed. The firmware runs the curve itself, so nothing has to keep running for it (SPEC.md §16, stage 1).

A curve in Laptux is `firmware` (the firmware's own curve) or eight points `TEMPERATURE:SPEED`, from cool to hot, with the speed in percent. `laptux set` also takes asusctl's form (`30c:0%,40c:10%,…`):

```bash
laptux get fan.cpu_curve
laptux set fan.cpu_curve 30:0,40:10,50:20,60:35,70:50,80:70,90:90,100:100
laptux set fan.cpu_curve firmware
```

Laptux refuses a curve whose temperatures or speeds go down (the kernel does too), points outside 0–120 °C and 0–100 %, and curves that are too slow for a hot laptop: from 80 °C the fans must run at least 20 %, from 90 °C at least 40 % (`laptux/core/curves.py`, SPEC.md §9). The Devices page shows which curve runs, with its points; editing curves in the app comes with roadmap package PK-X05.

**Without asusd**, the helper writes the eight points and then `pwmN_enable` = 1 (custom curve); `firmware` writes 2. What `asus-wmi` does, and what Laptux does about it:

| asus-wmi | Laptux |
|---|---|
| Writing a point turns the curve off until `pwmN_enable` is set to 1 again | Writes `pwmN_enable` last and reads it back |
| Changing the power mode turns every custom curve off: the firmware runs its own curve for the new mode | After Laptux changes the power mode (in the app, the tray or `laptux profile`), it writes the remembered curves again through the helper. A mode set through the helper shares its password prompt; a mode set through power-profiles-daemon needs none, so the prompt then comes for the curves. A mode change from the keyboard or another tool falls back to the firmware's curve, which is safe; the Devices page and `laptux status` show "Firmware curve". |
| The curve is not written again after a resume or a restart, and the driver's own "custom" flag may outlive the firmware's curve | The curve is persistent: the restore service writes it at boot (after power-profiles-daemon has applied its mode) and after every resume |
| Speeds are 0–255 in sysfs and percent in the firmware (`100 × value / 255`, rounded down) | Writes `255 × percent / 100` rounded up, so the firmware gets the percent you gave |

The write manifest names, per fan, only `pwmN_enable` and `pwmN_auto_point[1-8]_temp` / `_pwm` of the hwmon devices under `/sys/devices/platform/asus-nb-wmi/`, and the helper checks every curve again. With **Re-apply settings** off, nothing is written again.

**With asusd**, Laptux goes through its D-Bus interface `xyz.ljones.FanCurves` as your user. asusd keeps one set of curves per power mode (quiet and low-power share one) and applies it when the mode changes, so Laptux shows and changes the curves of the current power mode. `firmware` turns asusd's curve off and keeps its points.

| Method | Laptux |
|---|---|
| `FanCurveData(u mode)` → `a(sayayb)` | Reads the curves of the current mode: fan (`CPU`, `GPU`, `MID`), eight speeds (0–255), eight temperatures, enabled |
| `SetFanCurve(u mode, (sayayb) curve)` | Writes one fan's curve for the current mode. Laptux takes the signature and the fan's name from asusd's own answer. |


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
- notes in Diagnostics which settings stay with asusctl while asusd runs (Laptux changes the charge limit, the power mode and the fan curves through it), and that asusctl offers more ROG and TUF settings when it is not installed.

## Per-model data: `devices.toml`

Same format as [Lenovo](lenovo.md#per-model-data-devicestoml). The file has the ROG, TUF Gaming, Zenbook and Vivobook product lines and no model entries.

## Fixtures and tests

| Fixture | Shows |
|---|---|
| `asus/rog-zephyrus-g14` | ROG Zephyrus G14 GA403UV with asusd and supergfxd answering (in the demo store, as `busctl` would print them) next to power-profiles-daemon; CPU and GPU fan curves through asusd |
| `asus/tuf-gaming-a15` | TUF Gaming A15 FA507NV without the daemons: CPU and GPU fan curves through the helper, power modes through `platform_profile` |
| `asus/vivobook` | Vivobook 15 X1502ZA without the daemons: charge limit, power modes and keyboard backlight through the generic backends |

All are synthetic; the factory fan curves are illustrative. `tests/test_asus.py` covers naming, the `busctl` output parsing, the three D-Bus backends (no root, no sysfs writes, not persistent, the GPU switch's answer), daemons that do not answer (also only enabled, at boot), the conflict list and the diagnostics. `tests/test_asus_curves.py` covers the fan curves: the helper's writes and refusals, the manifest, restore at boot and after resume, writing the curves again after a power mode change, asusd per power mode (also the exact `busctl` call and the answers it may give), and an asusd that does not answer. `tests/test_curves.py` covers the curve value and its checks.

## Not implemented (yet)

- The `asus-armoury` firmware attributes (panel overdrive, mini-LED, GPU MUX, power limits; Linux 6.19+): read-only in the BIOS settings viewer of PK-X01 at most, changes stay with asusctl.
- Keyboard lighting (Aura), the AniMe and Slash displays: asusctl.
- Editing fan curves in the app: roadmap package PK-X05. Different curves per power mode without asusd.

## Checking a new machine

```bash
laptux report
cat /sys/class/dmi/id/sys_vendor /sys/class/dmi/id/product_name /sys/class/dmi/id/board_name
cat /sys/class/power_supply/BAT*/charge_control_end_threshold /sys/firmware/acpi/platform_profile_choices
systemctl is-active asusd supergfxd
busctl --system get-property xyz.ljones.Asusd /xyz/ljones xyz.ljones.Platform Version
busctl --system call org.supergfxctl.Daemon /org/supergfxctl/Gfx org.supergfxctl.Daemon Supported
grep . /sys/devices/platform/asus-nb-wmi/hwmon/hwmon*/{name,pwm*_enable,pwm*_auto_point*}
busctl --system --json=short call xyz.ljones.Asusd /xyz/ljones xyz.ljones.FanCurves FanCurveData u 0
```

To see the firmware's factory curve for the current power mode, write `3` to `pwmN_enable` (this also turns a custom curve off) and read the points again: `echo 3 | sudo tee /sys/devices/platform/asus-nb-wmi/hwmon/hwmon*/pwm1_enable`. Please add them to your hardware report; they show whether the floor in `laptux/core/curves.py` fits your model.
