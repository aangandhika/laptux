---
id: PK-V05
title: ASUS
size: M
status: in-progress
depends_on: []
---

# PK-V05: ASUS

## Scope

ASUS laptops already have a strong Linux tool set: `asusd`/`asusctl` and `supergfxd`. Laptux must not compete with them (SPEC.md §16): when those daemons run, Laptux talks to them over D-Bus; otherwise it uses the mainline drivers through the generic backends.

| What | With asusd / supergfxd | Without them |
|---|---|---|
| Charge limit | asusd D-Bus | `charge_control_end_threshold` (`asus-wmi`), generic |
| Power mode | asusd D-Bus | `platform_profile`, generic |
| GPU mode | supergfxd D-Bus | generic `gpu.mode` |
| Panel overdrive, mini-LED, GPU MUX, power limits | asusd | `asus-armoury` firmware attributes (read-only until PK-X01 decides on writing) |

## Sources

- [Documentation/ABI/testing/sysfs-platform-asus-wmi](https://github.com/torvalds/linux/blob/master/Documentation/ABI/testing/sysfs-platform-asus-wmi)
- [drivers/platform/x86/asus-wmi.c](https://github.com/torvalds/linux/blob/master/drivers/platform/x86/asus-wmi.c) and [drivers/platform/x86/asus-armoury.c](https://github.com/torvalds/linux/blob/master/drivers/platform/x86/asus-armoury.c)
- asusctl and supergfxctl: their repositories and D-Bus interface descriptions, read at the time of the work.

## Steps

- [x] Read the asusd and supergfxd D-Bus interfaces (service names, properties, methods) for their current releases. Record them in the session log. Commit.
- [x] ASUS plugin from the template: `VENDOR` (DMI `ASUSTeK COMPUTER INC.`), naming, product lines (ROG, TUF, Zenbook, Vivobook). Commit.
- [ ] D-Bus backends (`CommandFeature`) for charge limit, power mode and GPU mode when asusd or supergfxd is active, tried before the generic ones. Demo values in the fixture's `[demo]` table. Tests with and without the daemons. Commit.
- [ ] Synthetic fixtures `asus/rog-zephyrus-g14` (with asusd demo values) and `asus/vivobook` (generic only). Test. Commit.
- [ ] A diagnostics check that points to asusctl for what Laptux leaves to it. `docs/vendors/asus.md`, README and README.id.md support table, CHANGELOG, Indonesian strings. Commit.

## Done when

- With asusd or supergfxd running, Laptux never writes the sysfs attributes they own.
- Without them, the generic backends work on the Vivobook fixture.
- ASUS is listed as unverified.

## Session log

- 2026-12-04: package created (Phase 5).
- 2026-12-04: started. Research on asusctl 6.3.8 (June 2026: `asusd/src/lib.rs`, `ctrl_platform.rs`, `asus_armoury.rs`, `rog-platform/src/platform.rs`, `data/asusd.conf`) and supergfxctl 5.2.7 (`src/lib.rs`, `zbus_iface.rs`, `pci_device.rs`, `data/org.supergfxctl.Daemon.conf`), both on gitlab.com/asus-linux:
  - asusd: system bus name `xyz.ljones.Asusd` (since asusctl 6.1.0, February 2025; 6.0.12 and older used `org.asuslinux.Daemon`, which Laptux does not support), interface `xyz.ljones.Platform` at `/xyz/ljones`. Properties: `ChargeControlEndThreshold` (`y`, 20–100, stored in `/etc/asusd/` and written back when asusd starts), `PlatformProfile` (`u`: 0 balanced, 1 performance, 2 quiet, 3 low-power, 4 custom), `PlatformProfileChoices` (`au`), `Version` (`s`); also `PlatformProfileOnAc`/`OnBattery`, linked EPP, PPT groups and the methods `NextPlatformProfile`, `OneShotFullCharge`. Setting `PlatformProfile` also sets the EPP that asusd links to it. `xyz.ljones.AsusArmoury` objects carry the asus-armoury firmware attributes (panel overdrive, mini-LED, GPU MUX, power limits; mainline since Linux 6.19).
  - supergfxd: bus name and interface `org.supergfxctl.Daemon` at `/org/supergfxctl/Gfx`. Methods `Mode()` and `Supported()` return `u`/`au` (0 Hybrid, 1 Integrated, 2 NvidiaNoModeset, 3 Vfio, 4 AsusEgpu, 5 AsusMuxDgpu, 6 None); `SetMode(u)` returns the action the user must take (0 log out, 1 restart, 2 switch to Integrated first, 3 turn the eGPU off, 4 nothing); `PendingMode()`, `PendingUserAction()`, `Version()`. With the MUX in dGPU position, `Supported()` returns only AsusMuxDgpu.
  - Access: both D-Bus policies let members of the groups `adm`, `sudo`, `users` and `wheel` call them, so Laptux talks to them as the user, without pkexec. `busctl --system get-property|set-property|call` covers every call, as the power-profiles-daemon backend already does.
  - The asus-wmi sysfs attributes asusd owns: `charge_control_end_threshold` of the battery and `platform_profile` (plus fan curves, PPT and the armoury attributes, which Laptux does not offer). supergfxd owns the GPU mode (it switches drivers and the dGPU, which conflicts with prime-select and envycontrol).
  - Decisions: three D-Bus backends in the ASUS plugin, tried before the generic ones: charge limit and power mode through asusd, GPU mode through supergfxd. Not persistent (the daemons restore their own settings) and unprivileged. When asusd or supergfxd is active or enabled but Laptux cannot reach it, the backend still claims the setting, shows it as unknown and refuses changes with a hint, so the generic backends never write what the daemon owns (also at boot, before the daemon starts). Tests run against a small fake D-Bus in the demo store (`dbus:<service>:<member>` = busctl output), so the parsing is tested too. The conflict list stops warning about asusd and supergfxd when Laptux goes through them. The asus-armoury attributes stay with asusctl until PK-X01.
