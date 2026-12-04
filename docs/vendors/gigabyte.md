# Gigabyte

The Gigabyte plugin lives in `laptux/vendors/gigabyte/`. It is used when the DMI `sys_vendor` is `GIGABYTE`. The official kernel has no driver for Gigabyte laptops ([research](../research/gigabyte.md)), so a Gigabyte laptop gets the generic features only: battery status, power-profiles-daemon and the usual sensors. On AERO, AORUS and Gigabyte Gaming laptops, the out-of-tree module **[gigabyte-laptop-wmi](https://github.com/tangalbert919/gigabyte-laptop-wmi)** adds a charge limit and fan modes, which Laptux offers as **experimental** settings, like the msi-ec DKMS driver on MSI laptops. Laptux never installs the module.

**Support status: unverified.** The `gigabyte/aorus-16x` and `gigabyte/aero-15` fixtures are synthetic, and `docs/hardware/` has no report from a real Gigabyte laptop yet. A [hardware report](https://github.com/aangandhika/laptux/issues/new?template=hardware_report.yml) from your AERO or AORUS helps more than for any other brand: it decides whether these settings can stop being experimental.

**How the laptop is named.** Gigabyte puts the model in DMI `product_name` ("AORUS 16X ASG", "AERO 15 XC") and the line in `product_family` (`AERO`, `AORUS`, `GIGABYTE AERO`, `GIGABYTE GAMING`). Laptux shows the product name, adding "Gigabyte" to models such as "G6X 9KG". AORUS, AERO and Gigabyte Gaming are product lines in `devices.toml`.

## gigabyte-laptop-wmi

The module (GPL-2.0, DKMS, Fedora COPR packages) loads when DMI `board_vendor` is `GIGABYTE` and `product_family` is `AERO`, `AORUS`, `GIGABYTE AERO`, `GIGABYTE GAMING` or `Intel`, or `product_name` is `Aero 14`, `P64V6` or `P64V7`. Its node takes the module's name:

| Module | Node | Versions |
|---|---|---|
| `aorus_laptop` | `/sys/devices/platform/aorus_laptop/` | Since the rename of September 2024 (0.0.3, 0.1.0, 0.2.0) |
| `gigabyte_laptop` | `/sys/devices/platform/gigabyte_laptop/` | Before it |

Laptux reads whichever exists. The values it reads are what the module read from the embedded controller when it loaded, and what was written since.

## Settings

| Setting | Feature ID | Files | Backend | Tier | Root | Restored at boot |
|---|---|---|---|---|:---:|:---:|
| Stop charging at (60–100%) | `battery.charge_end_threshold` | `charge_mode`, `charge_limit` | Gigabyte `ChargeLimit` | experimental | ✔︎ | |
| Fan mode | `fan.mode` | `fan_mode` | Gigabyte `FanMode` | experimental | ✔︎ | |
| Temperatures and fans | — | hwmon `aorus_laptop` or `gigabyte_laptop` (shown as "Gigabyte · CPU", "Gigabyte · GPU", "Gigabyte · Mainboard", "Gigabyte · CPU fan") | generic | stable | | |

Both settings appear only after you turn on Experimental features in Settings (or add `--experimental` to a CLI command), carry an "Experimental" badge and are never restored at boot (SPEC.md §9). Diagnostics say when the module is loaded and which settings it offers, or, on AERO and AORUS laptops without it, that it exists.

### Charge limit

`charge_mode` is `0` (normal) or `1` (custom); `charge_limit` (60–100) applies only in custom mode. Laptux turns them into one setting:

| Laptux | Writes | Reads back as |
|---|---|---|
| 100 | `charge_mode` = `0` | `charge_mode` `0` |
| 60–99 | `charge_limit` first, then `charge_mode` = `1` | `charge_mode` not `0`, and `charge_limit` |

Versions before the rename read back custom mode as `4` (the raw register), so any value other than `0` counts as custom. Gigabyte's documentation says the charge limit does not work on the Aero 14-W/K, -W6 and -W7. Laptux refuses limits below 60, as the module does.

### Fan mode

| `fan_mode` | Laptux |
|---|---|
| `0` | "Normal": the firmware's own fan speeds |
| `1` | "Silent": quieter fans |
| `2` | "Gaming": faster fans for long, heavy loads |
| `3` custom, `4` auto maximum, `5` fixed | Shown when another tool chose them, never written: they need a fan curve (roadmap PK-X06) or a fixed speed |

Switching from one of the last three back to normal, silent or gaming turns the module's custom fan mode off. The `fan` shortcut of the CLI takes `normal`, `silent` and `gaming` here (`laptux --experimental fan gaming`).

### Never used

The write manifest names only `charge_mode`, `charge_limit` and `fan_mode`, at either node. Laptux never touches:

- `debug_method`: it calls arbitrary WMI methods, the raw firmware access SPEC.md §10 forbids;
- `fan_curve_index`, `fan_curve_data`, `fan_custom_speed`: fan curves are roadmap package PK-X06, and the custom speed changed its range between versions;
- `gpu_boost`: its values are not documented well enough yet;
- the read-only `fan_pwm`, `battery_cycle`, `light_sensor`, `power_on_time` and USB charging toggles.

## Other tools

| Tool | What Laptux does |
|---|---|
| Battery-Health-Charging (GNOME extension) | Writes the same `charge_mode` and `charge_limit`. Laptux lists it among the [conflicting tools](generic.md#conflicts-with-other-tools) like every battery extension. |
| GigaCenter (`gigacenter-daemon.service`) | Writes the embedded controller directly (`ec_sys` with `write_support=1`), so the module's values can be out of date. Laptux warns while its daemon runs. |

## Fixtures and tests

| Fixture | Shows |
|---|---|
| `gigabyte/aorus-16x` | AORUS 16X with gigabyte-laptop-wmi 0.2.0 at `aorus_laptop`: custom charge mode at 80%, normal fans, sensors, power-profiles-daemon |
| `gigabyte/aero-15` | AERO 15 XC with the module before its rename, at `gigabyte_laptop`: `charge_mode` reading `4`, silent fans, sensors |

Both are synthetic. `tests/test_gigabyte.py` covers naming, the module check, the charge limit and fan mode (experimental only, the helper, both nodes, refused values, states set by other tools), the write manifest (only three files, never `debug_method`), sensors, diagnostics and capture.

## Checking a new machine

```bash
laptux report
cat /sys/class/dmi/id/sys_vendor /sys/class/dmi/id/product_name /sys/class/dmi/id/product_family /sys/class/dmi/id/board_vendor
lsmod | grep -E 'aorus_laptop|gigabyte_laptop'
grep . /sys/devices/platform/*_laptop/{charge_mode,charge_limit,fan_mode} 2>/dev/null
```
