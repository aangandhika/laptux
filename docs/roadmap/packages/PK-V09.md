---
id: PK-V09
title: Gigabyte and AORUS (research spike)
size: S
status: done
depends_on: []
---

# PK-V09: Gigabyte and AORUS (research spike)

## Scope

A research spike. The result is a report, not code: what Linux can control on Gigabyte and AORUS laptops today, and whether a package is worth planning.

Known so far: the mainline `gigabyte-wmi` driver only reports temperatures through hwmon, and it matches desktop mainboards by DMI. Laptop features (power modes, charge limits, fans) are unknown.

## Sources

- [drivers/platform/x86/gigabyte-wmi.c](https://github.com/torvalds/linux/blob/master/drivers/platform/x86/gigabyte-wmi.c)
- Out-of-tree projects, forum threads and ACPI dumps found at the time of the work (cite each).

## Steps

- [x] Check `gigabyte-wmi` for laptop DMI matches and whether any mainline driver covers Gigabyte or AORUS laptops. Commit the notes.
- [x] Search for out-of-tree drivers and user reports (charge limit, power modes, fans). Record sources and findings. Commit.
- [x] Write `docs/research/gigabyte.md`: what works, what does not, and a proposal (a new package file, or "not now"). Commit.

## Done when

- `docs/research/gigabyte.md` exists with sources, and the roadmap either has a new package or says why not.

## Session log

- 2026-12-04: package created (Phase 5).
- 2026-12-04: started. The mainline kernel (torvalds/linux master, December 2026):
  - `drivers/platform/x86/gigabyte-wmi.c` is a **mainboard** temperature driver ("Gigabyte WMI temperature driver"). It binds to the WMI GUID `DEADBEEF-2001-0000-00A0-C90629100000` and reports up to six temperatures as hwmon `gigabyte_wmi`. Its DMI allowlist, removed in 2023 (commit 6f37c0343137), only ever listed desktop boards (B450, B550, B650, B660, X570, Z490, Z690 and others). Nothing for laptops.
  - No platform driver for Gigabyte, AERO or AORUS laptops exists, and no patch for one was found on the platform-driver-x86 list.
  - Gigabyte laptops do appear in quirk tables: `drivers/input/serio/i8042-acpipnpio.h` matches DMI `sys_vendor` `GIGABYTE` (M912, Spring Peak, T1005, P35 v2), so laptops report `GIGABYTE` as vendor.
  - So on mainline a Gigabyte laptop gets only what any laptop gets: battery status, power-profiles-daemon (CPU energy preference), CPU/GPU/SSD hwmon sensors. No charge limit, no firmware power modes, no fan control.
- 2026-12-04: out-of-tree drivers and tools (repositories checked on GitHub the same day):
  - **gigabyte-laptop-wmi** (tangalbert919, GPL-2.0, last push 2026-11-23): an out-of-tree module (`aorus-laptop.c`, DKMS) for AERO, AORUS, Gigabyte Gaming 2025+ and some P-series laptops; not for Sabre, older Gigabyte Gaming (Clevo designs) or U series. It needs the WMI GUIDs `ABBC0F6F-…` (WMBC) and `ABBC0F75-…` (WMBD) and DMI `board_vendor` `GIGABYTE` with `product_family` `AERO`, `AORUS`, `GIGABYTE GAMING` or `GIGABYTE AERO` (or a few legacy product names). Its platform device is `/sys/devices/platform/aorus_laptop/` (`gigabyte_laptop` in older versions):
    - `fan_mode` 0–5 (normal, silent, gaming, custom, auto, fixed), `fan_custom_speed` (0–229 since 0.2.0, 25–100 in steps of 5 before), `fan_curve_index`/`fan_curve_data`, `fan_pwm` (read-only);
    - `charge_mode` 0 normal / 1 custom and `charge_limit` 60–100 (only with custom mode; not on Aero 14-W/K, -W6, -W7);
    - `gpu_boost`, read-only `battery_cycle`, `light_sensor`, `power_on_time`, `usb_charge_s3_toggle`, `usb_charge_s4_toggle`, `has_dgpu_ejector`;
    - `debug_method`, which calls arbitrary WMI methods (never to be used);
    - hwmon with CPU/GPU/mainboard temperatures, up to four fans and read-only PWM.
    Packaged in Fedora COPR (ethernium/aorus-laptop, dpratt/aorus-laptop). Not submitted upstream.
  - **Battery-Health-Charging** (GNOME extension, maniacx) drives `charge_mode` and `charge_limit` at either path.
  - **GigaCenter** (Rust CLI, fan mode and battery threshold, only the AORUS 16X 2024 tested, last push 2026-07-23), **alfc** (fan control with a browser UI for the AORUS 15/15G, last push 2025-02-05), **aeroctl** (2020, stale), **AeroControlCenter** (Aero 15 Classic). Older approaches write EC registers through `ec_sys` (p37-ec projects), which SPEC §10 forbids.
- 2026-12-04: done. `docs/research/gigabyte.md` summarises the findings with sources. Proposal: package **PK-V10** (Gigabyte AERO and AORUS, size M), a plugin whose charge limit and fan mode use gigabyte-laptop-wmi and are all experimental, like msi-ec DKMS; never `debug_method` or fan curves. Added to SPEC.md §17 and the roadmap index. Best started with a hardware report from an AERO or AORUS owner.
