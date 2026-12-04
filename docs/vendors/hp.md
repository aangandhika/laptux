# HP

The HP plugin lives in `laptux/vendors/hp/`. It is used when the DMI `sys_vendor` is `HP` (older models: `Hewlett-Packard`). It covers OMEN and Victus laptops through the mainline **`hp-wmi`** driver: power modes and fan readings use standard interfaces that the [generic backends](generic.md) handle, and the plugin adds a maximum fan speed switch (experimental), naming and a driver check. On HP's business lines (EliteBook, ProBook, ZBook) Laptux shows the BIOS settings of `hp-bioscfg`, read-only (see below).

**Support status: unverified.** The `hp/victus-16-d1` and `hp/omen-16-wf1` fixtures are synthetic, and `docs/hardware/` has no report from a real HP laptop yet. A [hardware report](https://github.com/aangandhika/laptux/issues/new?template=hardware_report.yml) from your model helps. `hp-wmi` gains boards with almost every kernel release, so a recent kernel matters more than on other brands.

## How the driver tells models apart

`hp-wmi` chooses power modes and fan control by DMI `board_name`, a four-digit hex ID such as `8A26`:

| Family | Example boards | Power modes (`platform_profile`) | Fan control |
|---|---|---|---|
| OMEN (list taken from OMEN Command Center) | `8572`, `88F5`, `8A42`, `8BAD` | `cool`, `balanced`, `performance` | maximum or automatic |
| Victus 16-d and 16-e | `88EE`, `88F8`, `8A25`, `8A26` | `quiet`, `balanced`, `performance` | maximum or automatic |
| Boards with board data (Victus S, newer OMEN) | `8A3D`, `8BAA`, `8C77`, `8D26` | `low-power` (the driver's equivalent of Eco), `balanced`, `performance` | maximum, automatic, and manual speeds in the driver |
| Other HP laptops with the WMI thermal interface | — | `quiet`, `cool`, `balanced`, `performance` | maximum or automatic where fans are reported |

**How the laptop is named.** HP puts the model in DMI `product_name` ("Victus by HP Laptop 16-d1xxx", "OMEN by HP Gaming Laptop 16-wf1xxx"). Laptux shows it as it is and the board ID as machine type (`support.describe_device()`). OMEN and Victus are product lines in `devices.toml`.

## Settings

| Setting | Feature ID | Interface | Backend | Tier | Root | Restored at boot |
|---|---|---|---|---|:---:|:---:|
| Power mode | `power.profile` | power-profiles-daemon, else `platform_profile` (handler `hp-wmi`) | generic | stable | — / ✔︎ | |
| Maximum fan speed | `fan.boost` | `pwm1_enable` of the hwmon device `hp` | HP `MaxFanSpeed` | experimental | ✔︎ | |
| Temperatures and fans | — | hwmon (`hp` for the fans, shown as "HP · fan 1", "HP · fan 2") | generic | stable | | |

## Maximum fan speed

The hwmon device of `hp-wmi` lives under the platform device: `/sys/devices/platform/hp-wmi/hwmon/hwmon<N>/`, name `hp`. Its `pwm1_enable` takes:

| Value | Meaning | In Laptux |
|---|---|---|
| `0` | Maximum speed; the driver re-sends it every 90 seconds so the EC keeps it | "Maximum fan speed" on |
| `1` | Manual speeds (`pwm1_input`, `pwm2_input`), only on boards with board data | Shown as an unknown state, never written |
| `2` | Automatic, the default when the driver loads | "Maximum fan speed" off |

Manual speeds come with fan curves, roadmap package PK-X12, which waits for a hardware report. The switch is **experimental** (SPEC.md §17: HP fan control stays experimental until a hardware report confirms it), so it appears only after you turn on Experimental features, carries a badge, and is never re-applied at boot. The write manifest names only `pwm1_enable` under `/sys/devices/platform/hp-wmi/hwmon/`, so Laptux can never write the fans of another chip. When no fan is usable, the driver hides `pwm1_enable` and the setting disappears.

## Diagnostics

`support.checks()` warns, with a link to this page and on the dashboard, when an OMEN or Victus has no `hp_wmi` module loaded.

## Per-model data: `devices.toml`

Same format as [Lenovo](lenovo.md#per-model-data-devicestoml). Today the file has the OMEN and Victus product lines and no model entries.

## Fixtures and tests

| Fixture | Shows |
|---|---|
| `hp/victus-16-d1` | Board `8A26`: the Victus power modes through `platform_profile`, both fans, `pwm1_enable` |
| `hp/omen-16-wf1` | Board `8C77`: board-data modes behind power-profiles-daemon, both fans, manual speeds in the driver |

Both are synthetic. `tests/test_hp.py` covers naming, the generic power modes and sensors, the maximum fan speed (experimental only, writes through the helper, the manual state, a missing `pwm1_enable`, the write manifest) and the diagnostics.

## Not implemented (yet)

- Manual fan speeds and curves: roadmap package PK-X12, after a hardware report.
- **GPU MUX switch.** Since July 2026 (commit 59f586eb9394) `hp-wmi` has `/sys/devices/platform/hp-wmi/gpu_mux_mode`. Reading it gives the firmware's mode bits, while writing takes an index (`0` hybrid, `1` discrete, `2` Optimus, `3` integrated) that must be among the modes the firmware reports; the change applies after a restart. Laptux does not offer it yet: it needs a way to show both forms consistently and a test on a real OMEN.
- Keyboard lighting (OMEN four-zone RGB): not in `hp-wmi`.
- Changing BIOS settings on EliteBook, ProBook and ZBook.

## Business models: BIOS settings

EliteBook, ProBook and ZBook laptops expose their BIOS settings through `hp-bioscfg` at `/sys/class/firmware-attributes/hp-bioscfg/`. Laptux shows them **read-only** in `laptux bios` and on the BIOS settings page ([generic viewer](generic.md#bios-settings-viewer)), sorted into groups such as Battery and power ("Battery Health Manager", "Fast Charge"), Ports and devices ("Backlit keyboard timeout"), Boot ("UEFI Boot Order") and Security ("Secure Boot", "TPM State"). HP's values are readable without root.

What is specific to HP:

- Setting names are the BIOS setup's own wording, so no extra words are needed.
- Integers give their range as `lower_bound` and `upper_bound`, ordered lists their entries as `elements` (`current_value` separated by commas).
- `Sure_Start` (type `sure-start`, an audit log) is not a setting and is not shown.
- HP's firmware also lists identifiers and keys as settings: "Serial Number", "Asset Tracking Number", "Ownership Tag", "UUID", "System Board CT Number", the Secure Platform Management keys and the password policy. Laptux skips all of them, in the viewer, the JSON and `laptux report --capture`, and never reads `authentication/` ("Setup Password", "Power-On Password").
- `prerequisites` (a WMI query that tells whether a setting needs the setup password) is not shown.

Changing BIOS settings is not offered. The `hp/elitebook-840` fixture (EliteBook 840 G10, synthetic) has HP's types, Sure Start and secret settings with obvious placeholder values.

## Checking a new machine

```bash
laptux report
cat /sys/class/dmi/id/sys_vendor /sys/class/dmi/id/product_name /sys/class/dmi/id/board_name
cat /sys/firmware/acpi/platform_profile_choices
ls /sys/devices/platform/hp-wmi/hwmon/*/
cat /sys/devices/platform/hp-wmi/hwmon/*/pwm1_enable
```
