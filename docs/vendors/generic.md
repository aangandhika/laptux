# Standard Linux interfaces (generic backends)

The generic backends in `laptux/backends/generic/` work on any laptop, with or without a vendor plugin. They use standard kernel classes and desktop services. A vendor plugin such as [Lenovo](lenovo.md) is tried first and only adds what is missing here.

Fixture: `tests/fixtures/sysfs/generic/generic-only` (a laptop with no vendor plugin: `platform_profile`, a stop threshold and a keyboard backlight).

## Battery charging

### `charge_types`

`/sys/class/power_supply/BAT*/charge_types` lists the supported modes, with the active one in brackets (`Fast Standard [Long_Life]`). Several drivers use it, such as `ideapad_laptop` and `dell-laptop`.

| Token | Value in Laptux | Generic label |
|---|---|---|
| `Standard` | `standard` | Standard |
| `Long_Life` | `conservation` | Long life |
| `Fast` | `rapid` | Fast charging |
| `Adaptive` | `adaptive` | Adaptive |
| `Custom` | `custom` | Custom (uses the start/stop thresholds) |
| `Trickle` | `trickle` | Trickle |
| `Bypass` | `bypass` | Bypass |

Unknown tokens are shown as they are. A vendor plugin can rename the choices, for example "Conservation mode" on Lenovo.

### Charge to full while off

A charging mode such as Conservation mode is kept by the firmware, so it also holds while the laptop is off. With **Battery → Charge to full while off** on, Laptux lifts it when you shut down, so the battery charges to 100 % while the laptop is off, and puts it back when the laptop starts. The switch is off by default: leave it off to keep the limit while the laptop is off too. Turning it on first shows a warning with the points below, and it only turns on after **Turn On**.

- `laptux-shutdown.service` runs from boot without a process. Its stop command, `laptux-helper shutdown`, acts only when the system powers off: a reboot, halt or suspend changes nothing.
- If `battery.charge_mode` is `conservation`, `adaptive`, `custom` or `bypass`, the helper saves that value in `/var/lib/laptux/state.json` (`lifted`) and writes `standard`. `laptux-restore.service` writes the saved value back at the next start, even with Battery → Startup turned off.
- Start/stop thresholds are not lifted.
- **Dual boot:** if the next start is another system, such as Windows, the mode is still lifted there until Linux starts again.
- **Forced power off** (holding the power button) or a power cut: the stop command does not run, and the mode stays as it was.
- Starting with a full battery and the charger in, the limit holds the battery near 100 % (it does not discharge to the limit). Turn the switch off if the laptop stays plugged in for days.

### Thresholds

`/sys/class/power_supply/BAT*/charge_control_start_threshold` and `charge_control_end_threshold`; the older names `charge_start_threshold` and `charge_stop_threshold` work too. They are two features, `battery.charge_start_threshold` and `battery.charge_end_threshold`. The kernel rejects a start at or above the stop, so the CLI, the GUI, the helper and the restore service all write them in a safe order (`registry.write_order()`). Some laptops, such as many ASUS models, only have the stop threshold.

### `charge_behaviour`

`[auto] inhibit-charge force-discharge`, for example on ThinkPad. It is a temporary override: Laptux never re-applies it at boot.

### Battery status

Capacity, health, cycle count, power draw, voltage and time left come from `/sys/class/power_supply` (read-only). Batteries with `scope=Device`, such as a wireless mouse, are ignored.

## Power mode

1. **power-profiles-daemon or tuned-ppd over D-Bus** (`org.freedesktop.UPower.PowerProfiles`, or the older `net.hadess.PowerProfiles`). It runs as the user, so no root is needed, and GNOME and KDE stay in sync. The daemon maps its three profiles onto the firmware.
2. **`/sys/firmware/acpi/platform_profile`** with `platform_profile_choices`, used when no daemon is running. Writing needs root. `custom` is a state the kernel reports and refuses to accept here, so it is shown but never offered.

## Keyboard backlight

UPower's `KbdBacklight` D-Bus interface when available (no root), else the LED class `/sys/class/leds/*::kbd_backlight` (root). Levels are named Off, Low, (Medium,) High from `max_brightness`.

## Touchpad

GNOME's `org.gnome.desktop.peripherals.touchpad send-events` through `gsettings`: on, off, or off while a mouse is connected. It only appears when `/proc/bus/input/devices` lists a touchpad. It works on X11 and Wayland, without root.

## Microphone

Mutes the default input device with `wpctl` (PipeWire), else `pactl` (PulseAudio), as the user.

## Graphics

GPUs are found by PCI class (`0x0300`, `0x0302`, `0x0380`). The sleeping or active state comes from `power/runtime_status` and `power_state`, and reading them never wakes a sleeping GPU. `nvidia-smi` would, so NVIDIA telemetry is only queried when the GPU is already active. The state shows as a pill (`summary.gpu_state`): grey while sleeping; an active discrete GPU is yellow on battery and green on the adapter; an active integrated GPU stays grey, since it drives the screen.

GPU mode uses `prime-select` (Ubuntu's `nvidia-prime`: `on-demand`, `nvidia`, `intel`) or `envycontrol` (`hybrid`, `nvidia`, `integrated`). The change needs a restart. On laptops without a MUX switch the built-in screen always runs on the integrated GPU; a vendor's `devices.toml` can say so for a model.

## Sensors

Temperatures and fan speeds from `/sys/class/hwmon/*/temp*_input` and `fan*_input`, with their `*_label`. Read-only, no root.

## ChromeOS embedded controller

Chromebooks and Framework laptops share the ChromeOS EC drivers. `cros_charge-control` (Linux 6.11+) adds `charge_behaviour` and the thresholds the EC supports to the battery, `cros_ec_hwmon` reports temperatures and fans (shown as "EC"), and `cros_kbd_led_backlight` creates `chromeos::kbd_backlight`. All of them are handled here. See [Framework](framework.md) for the case where the EC keeps its own charge limit.

## Firmware attributes

`/sys/class/firmware-attributes/<device>/attributes/<name>/` is the standard class for BIOS settings (`Documentation/ABI/testing/sysfs-class-firmware-attributes`). Drivers such as `samsung-galaxybook`, `think-lmi`, `dell-wmi-sysman` and `hp-bioscfg` use it. What an attribute means depends on the driver, so there is no generic feature for it: `backends/generic/firmware_attributes.py` has `FirmwareAttributeToggle` (an `enumeration` with possible values `0;1`), and vendor plugins subclass it with the device and attribute name ([Samsung](samsung.md) does).

### BIOS settings viewer

`laptux bios` and the "BIOS settings" page show every setting of every device in the class, **read-only**: its name, type (choice, number, text, HP's ordered list), current value and what it accepts (`possible_values`, `min_value`/`max_value`/`scalar_increment`, `max_length`, `elements`), and whether changes wait for a restart (`pending_reboot`). The page appears only on laptops whose firmware has such a device, reads in the background (think-lmi answers every read through WMI) and has a search field; `laptux bios WORD` filters too, and `laptux bios --json` gives everything.

| Device | Driver | Laptops |
|---|---|---|
| `thinklmi` | think-lmi | ThinkPad, ThinkCentre and other Lenovo business models |
| `lenovo-wmi-other-<n>` | lenovo-wmi-other | Lenovo Legion models (power limits) |
| `dell-wmi-sysman` | dell-wmi-sysman | Dell business models (Latitude, Precision, OptiPlex) |
| `hp-bioscfg` | hp-bioscfg | HP business models (EliteBook, ProBook, ZBook) |
| `samsung-galaxybook` | samsung-galaxybook | Samsung Galaxy Book2 and newer |
| `asus-armoury` | asus-armoury | ASUS laptops, Linux 6.19+ |
| `coreboot-cfr` | coreboot-cfr | Laptops with coreboot options |

What the viewer leaves out:

- `authentication/` (BIOS passwords and certificates) is never read.
- Settings whose name or display name looks like a password, serial number, asset or ownership tag, UUID or CT number are skipped, and UUIDs and MAC addresses in values are replaced. The same rules apply to `laptux report --capture`, which now includes these settings.
- think-lmi and dell-wmi-sysman let only root read `current_value`. The page says how many values that hides; `sudo laptux bios` shows them.

Settings are sorted into groups by words in their name and display name, checked in this order: Security, Boot, Virtualization, Network, Ports and devices, Battery and power, Other (`firmware_attributes.GROUPS`; short words that hide inside others, such as "lan" in "balanced", are not used). Each setting shows its type, what it accepts and, when the value is hidden or differs from it, the default. A vendor plugin can give values its own words and correct a group with `BIOS_SETTINGS` ([Dell](dell.md#business-models-bios-settings) does). Integers take their range from `min_value`/`max_value` or HP's `lower_bound`/`upper_bound`; types other than the four documented ones (HP's `sure-start` audit log) are not settings.

Changing BIOS settings is not offered: it can need the BIOS admin password and can leave a machine unable to boot, so it needs its own decision in SPEC.md first. HP and Dell business models: see [HP](hp.md#business-models-bios-settings) and [Dell](dell.md#business-models-bios-settings).

## Firmware updates

`fwupdmgr get-updates --json` on the System page, for models published on LVFS.

## Conflicts with other tools

Two programs that write the same setting undo each other's changes, and the setting "does not stick". `laptux/core/conflicts.py` looks for them; the warnings appear on the dashboard (with a link to this section), on the Diagnostics page, in `laptux doctor` and in `laptux status` (`--json` has a `conflicts` list).

| Tool | When Laptux warns | What to do |
|---|---|---|
| TLP | `tlp.service` runs and `/etc/tlp.conf` or `/etc/tlp.d/*.conf` set `START/STOP_CHARGE_THRESH_BAT<n>` | Remove those settings, or let TLP manage charging |
| TLP | `tlp.service` runs without `tlp-pd` while Laptux writes `platform_profile` (TLP 1.10+ sets it per profile by default) | Enable `tlp-pd`: it provides the power-profiles D-Bus service, and Laptux then switches TLP's profiles |
| TLP and power-profiles-daemon | both run | Keep only one |
| auto-cpufreq | it runs next to power-profiles-daemon, or `/etc/auto-cpufreq.conf` sets `platform_profile` or `enable_thresholds = true` | Mask power-profiles-daemon as auto-cpufreq asks, or remove those settings |
| TuneD | `tuned.service` runs without `tuned-ppd` while Laptux writes `platform_profile` | Install `tuned-ppd`, which provides the power-profiles service |
| power-profiles-daemon and tuned-ppd | both are enabled | Disable one: only one can own the service |
| system76-power | `com.system76.PowerDaemon.service` runs | Let only one tool change power profiles and charge thresholds |
| asusd | `asusd.service` runs and Laptux changes the charge limit or power mode without it (on ASUS laptops Laptux goes through asusd, see [asus.md](asus.md)) | Change the charge limit and power mode with `asusctl`, or stop asusd |
| supergfxd | `supergfxd.service` runs and Laptux switches the GPU mode without it (on ASUS laptops Laptux goes through supergfxd) | Change the GPU mode with `supergfxctl`, or stop supergfxd |
| Div Acer Manager Max | `damx-daemon.service` (or the older `DAMX-Daemon.service`) runs | Use one app for the power mode, fans and battery limiter of Acer laptops with Linuwu-Sense |
| GigaCenter | `gigacenter-daemon.service` runs | It writes the embedded controller of Gigabyte laptops directly; use one app for the charge limit and fan mode |
| GNOME Shell | a battery extension such as Battery-Health-Charging is installed | Use one of them for charging |
| UPower | GNOME's "Preserve Battery Health" is on (Diagnostics only) | Fine with a charge limit; turn it off for full or fast charging |

A daemon that owns the power-profiles D-Bus service (power-profiles-daemon, `tlp-pd`, `tuned-ppd`) is not a conflict by itself: Laptux changes the power mode through it. Vendor plugins add their own checks, such as MControlCenter on MSI laptops.

Service states come from one `systemctl is-active` and one `systemctl is-enabled` call. On recorded laptops the demo store answers instead (`service:<unit>`, `enabled:<unit>`, `upower:ChargeThresholdEnabled`), so every check has a test.

`laptux doctor` also checks for `pkexec`, the helper and a loaded `acpi_call` module.

## Checking a new machine

```bash
laptux report
ls /sys/class/power_supply/BAT*/
cat /sys/class/power_supply/BAT*/charge_types
cat /sys/firmware/acpi/platform_profile_choices
ls /sys/class/leds/ | grep kbd_backlight
```
