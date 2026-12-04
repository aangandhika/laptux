# Research: Gigabyte, AERO and AORUS laptops on Linux

Roadmap package PK-V09, December 2026. A research spike: what Linux can control on Gigabyte laptops today, and whether Laptux should support them. No real hardware was used; every claim below comes from the kernel source, the projects' repositories and their documentation, read on 2026-12-04.

**Follow-up:** the proposal below was implemented the same day in [PK-V10](../roadmap/packages/PK-V10.md); see [docs/vendors/gigabyte.md](../vendors/gigabyte.md).

## Summary

- **The official kernel has no Gigabyte laptop driver.** A Gigabyte laptop gets only what any laptop gets: battery status, power-profiles-daemon and the usual CPU, GPU and SSD sensors. No charge limit, no firmware power or fan modes.
- **One out-of-tree driver covers AERO and AORUS laptops:** [gigabyte-laptop-wmi](https://github.com/tangalbert919/gigabyte-laptop-wmi) (GPL-2.0, maintained). It offers a charge limit, fan modes, sensors and GPU boost, through attributes of its own.
- **Proposal:** a new package, [PK-V10](../roadmap/packages/PK-V10.md), adds a Gigabyte plugin whose settings are all **experimental** (SPEC.md §9): the same model as the MSI plugin with msi-ec DKMS. Laptux would not install the driver.

## The official kernel

| Driver | What it is | Laptops? |
|---|---|---|
| `drivers/platform/x86/gigabyte-wmi.c` | "Gigabyte WMI temperature driver": up to six mainboard temperatures as hwmon `gigabyte_wmi`, through the WMI GUID `DEADBEEF-2001-0000-00A0-C90629100000` | No. Its DMI allowlist (removed in 2023, commit 6f37c0343137) only ever held desktop boards: B450, B550, B650, B660, X570, Z490, Z690 and others. |
| `drivers/input/serio/i8042-acpipnpio.h` | Keyboard controller quirks | Lists Gigabyte laptops (M912, Spring Peak, T1005, P35 v2) by DMI `sys_vendor` `GIGABYTE`: laptops report that vendor. |
| Audio and Bluetooth quirk tables | Device fixes | Desktop boards and peripherals. |

No platform driver for AERO, AORUS or other Gigabyte laptops exists, and no patch for one was found on the platform-driver-x86 list.

## gigabyte-laptop-wmi (out of tree)

A kernel module by Albert Tang ([repository](https://github.com/tangalbert919/gigabyte-laptop-wmi), `aorus-laptop.c`, DKMS, Fedora COPR packages `ethernium/aorus-laptop` and `dpratt/aorus-laptop`). It talks to the embedded controller through the WMI methods `WMBC` (`ABBC0F6F-8EA1-11D1-00A0-C90629100000`) and `WMBD` (`ABBC0F75-8EA1-11D1-00A0-C90629100000`).

**Laptops.** It loads only when both GUIDs exist and DMI `board_vendor` is `GIGABYTE` with `product_family` `AERO`, `AORUS`, `GIGABYTE GAMING` or `GIGABYTE AERO` (plus a few legacy names such as `Aero 14`). Its README lists all AERO and AORUS models, Gigabyte Gaming from 2025 (A16 GA6H) and some P-series models. Sabre and older Gigabyte Gaming models (G5, G7) are rebadged Clevo laptops and need a Clevo driver instead; U-series models are not supported.

**Attributes** in `/sys/devices/platform/aorus_laptop/` (`gigabyte_laptop` in older versions):

| Attribute | Values | Use for Laptux |
|---|---|---|
| `charge_mode` | `0` normal, `1` custom | Charge limit, together with `charge_limit` |
| `charge_limit` | 60–100, only applied in custom mode (not on Aero 14-W/K, -W6, -W7) | `battery.charge_end_threshold` (experimental) |
| `fan_mode` | `0` normal, `1` silent, `2` gaming, `3` custom, `4` auto, `5` fixed | `fan.mode` (experimental): normal, silent, gaming |
| `fan_custom_speed` | 0–229 since 0.2.0 (25–100 in steps of 5 before) | No: the range changed between versions |
| `fan_curve_index`, `fan_curve_data` | 15 editable curve points | Not yet: fan curves are roadmap package PK-X06 |
| `gpu_boost` | NVIDIA Dynamic Boost on/off (three modes on RTX 3000 and newer) | Later, once its values are documented |
| `fan_pwm`, `battery_cycle`, `light_sensor`, `power_on_time`, `usb_charge_s3_toggle`, `usb_charge_s4_toggle`, `has_dgpu_ejector` | Read-only | Diagnostics at most |
| `debug_method` | Calls arbitrary WMI methods | **Never.** It is the kind of raw access SPEC.md §10 forbids. |

**Sensors.** Its hwmon device reports CPU, GPU and mainboard temperatures and up to four fans in RPM; the generic sensor backend shows them without any plugin code.

**Status.** Maintained (last push 2026-11-23), about 90 stars, not submitted upstream. The node path and the `fan_custom_speed` range changed between versions, so a Laptux backend has to read what is there rather than assume a version.

## Other tools

| Project | What it does | Notes |
|---|---|---|
| [Battery-Health-Charging](https://github.com/maniacx/Battery-Health-Charging) (GNOME extension) | Writes `charge_mode` and `charge_limit` of gigabyte-laptop-wmi, at either path | Would conflict with Laptux on the same attributes (PK-X02) |
| [GigaCenter](https://github.com/Vaider7/GigaCenter) | Rust CLI for fan mode and battery threshold | Only the AORUS 16X (2024) tested |
| [alfc](https://github.com/yurii-sio2/alfc) | Fan control with a browser UI for the AORUS 15 and 15G | Last push 2025-02 |
| [aeroctl](https://github.com/cabal95/aeroctl), AeroControlCenter | Charge stop and Aero 15 controls | Stale (2020) or limited to the Aero 15 Classic |
| p37-ec projects | Write EC registers through `ec_sys` | Raw EC writes: SPEC.md §10 forbids them |

## Proposal

Add [PK-V10: Gigabyte AERO and AORUS](../roadmap/packages/PK-V10.md), size M:

- A `gigabyte` plugin matching DMI `GIGABYTE`, with AERO and AORUS naming.
- **Experimental** backends on the gigabyte-laptop-wmi attributes, at either node path: the charge limit (writes `charge_mode` and `charge_limit` together; 100 means normal charging) and the fan mode (normal, silent, gaming). Nothing persistent, nothing from `debug_method`, no fan curves.
- Diagnostics: the driver is missing (with a link to the docs and the project), or another tool such as Battery-Health-Charging manages the limit.
- Synthetic fixtures for both node paths, and `docs/vendors/gigabyte.md`.

Why experimental and not now-or-never: the driver is maintained, packaged and already used by other tools, and Laptux has the experimental tier for exactly this case (msi-ec DKMS). But no Gigabyte laptop has been tested, so the plugin stays unverified until someone with an AERO or AORUS sends a hardware report; that report would be the best moment to start the package.

## Sources

- Linux kernel, torvalds/linux master (December 2026): `drivers/platform/x86/gigabyte-wmi.c` and its history, `drivers/input/serio/i8042-acpipnpio.h`, `sound/hda/codecs/realtek/alc882.c`.
- [tangalbert919/gigabyte-laptop-wmi](https://github.com/tangalbert919/gigabyte-laptop-wmi): `README.md`, `USAGE.md`, `HWMON.md`, `aorus-laptop.c`.
- [maniacx/Battery-Health-Charging](https://github.com/maniacx/Battery-Health-Charging): `devices/Gigabyte.js`.
- [Vaider7/GigaCenter](https://github.com/Vaider7/GigaCenter), [yurii-sio2/alfc](https://github.com/yurii-sio2/alfc), [cabal95/aeroctl](https://github.com/cabal95/aeroctl).
