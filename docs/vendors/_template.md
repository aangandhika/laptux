# Example (vendor page template)

> Copy this file to `docs/vendors/<id>.md` when you add a vendor plugin, replace "Example" and every *italic note*, and delete sections that do not apply. [lenovo.md](lenovo.md) and [msi.md](msi.md) are complete examples. The plugin itself starts from `laptux/vendors/_template/`; CONTRIBUTING.md ("Adding a vendor") has the steps.

The Example plugin lives in `laptux/vendors/example/`. It is used when the DMI `sys_vendor` starts with `Example Computer Co.`, and it only adds what the [generic backends](generic.md) do not cover. *Name the kernel drivers it relies on, and say whether they are mainline or out-of-tree.*

**Support status: unverified.** *Keep this until `docs/hardware/<id>.md` has a report from a real laptop. Say which fixtures exist and that they are synthetic.* A [hardware report](https://github.com/aangandhika/laptux/issues/new?template=hardware_report.yml) from your model helps.

## Series and drivers

| Series | Driver | What Laptux offers |
|---|---|---|
| *Example Pro* | *`example_laptop` (mainline, Linux 6.x+)* | *Charge limit, power modes, Fn Lock* |

*Explain how the product line is recognised (`[[series]]` keywords in `devices.toml`) and how the laptop is named (which DMI field holds the model, `support.describe_device()`).*

## Settings

| Setting | Feature ID | Interface | Backend | Tier | Root | Restored at boot |
|---|---|---|---|---|:---:|:---:|
| *Fn Lock* | `keyboard.fn_lock` | *`/sys/devices/platform/example-laptop/fn_lock`* | *Example `ExampleFnLock`* | stable | ✔︎ | |
| *Charge limit* | `battery.charge_end_threshold` | `power_supply/BAT*/charge_control_end_threshold` | generic | stable | ✔︎ | ✔︎ |

*One row per setting, generic ones included. Tier follows the interface (SPEC.md §9): attributes that only an out-of-tree driver has are experimental and never restored at boot.*

## Example wording

*The plugin's `LABELS`: the brand's own names for generic features, next to the generic label.*

| Feature | Example label | Generic label |
|---|---|---|
| *`battery.charge_mode` = `conservation`* | *Battery Saver* | Long life |

## Details per interface

*One section per driver interface: the attribute, its values (and where the choices come from), kernel versions, quirks, and anything Laptux deliberately does not offer.*

## Diagnostics

*What `support.checks()` reports, for example a driver that is not loaded. Checks with a link also show on the dashboard.*

## Per-model data: `devices.toml`

*The models listed, each with what was verified and how. Same format as [Lenovo](lenovo.md#per-model-data-devicestoml).*

## Fixtures and tests

| Fixture | Shows |
|---|---|
| *`example/example-pro-14`* | *What the fixture covers* |

*Name the test file and what it checks.*

## Not implemented (yet)

*Features of the brand's Windows app that Linux cannot offer today, and pointers to other projects.*

## Checking a new machine

```bash
laptux report
cat /sys/class/dmi/id/sys_vendor /sys/class/dmi/id/product_name
ls /sys/devices/platform/example-laptop/
```
