---
id: PK-V06
title: HP and Dell business lines
size: M
status: done
depends_on: [PK-X01]
---

# PK-V06: HP and Dell business lines

## Scope

HP (EliteBook, ProBook, ZBook) and Dell (Latitude, Precision, OptiPlex) business laptops expose their BIOS settings through the standard firmware-attributes class: `hp-bioscfg` and `dell-wmi-sysman`. PK-X01 builds the generic viewer; this package adds vendor knowledge on top: which attributes matter (battery charge configuration, USB power, keyboard backlight timeout), their wording, and fixtures.

Writing BIOS settings needs an admin password on many machines and can lock users out; this package stays read-only unless PK-X01 settled a safe write model.

## Sources

- [Documentation/ABI/testing/sysfs-class-firmware-attributes](https://github.com/torvalds/linux/blob/master/Documentation/ABI/testing/sysfs-class-firmware-attributes) (includes the HP-specific `ordered-list` type)
- [drivers/platform/x86/hp/hp-bioscfg/](https://github.com/torvalds/linux/blob/master/drivers/platform/x86/hp/hp-bioscfg)
- [drivers/platform/x86/dell/dell-wmi-sysman/](https://github.com/torvalds/linux/blob/master/drivers/platform/x86/dell/dell-wmi-sysman)
- Dell's own charge settings: [drivers/platform/x86/dell/dell-laptop.c](https://github.com/torvalds/linux/blob/master/drivers/platform/x86/dell/dell-laptop.c) (`charge_types` on many Latitudes)

## Steps

- [x] Check what PK-X01 delivered and what is still missing for HP and Dell. Record it. Commit.
- [x] Read both drivers and list the attributes worth showing, with their types. Record it. Commit.
- [x] Synthetic fixtures `hp/elitebook-840` and `dell/latitude-7440` with a realistic firmware-attributes tree (no serial numbers or asset tags). Test. Commit.
- [x] Vendor wording and grouping for the viewer (plugin `LABELS` or a new hook), plus Dell's `charge_types` through the generic backend. Tests. Commit.
- [x] Docs (`docs/vendors/hp.md`, `docs/vendors/dell.md`), README and README.id.md support table, CHANGELOG, Indonesian strings. Commit.

## Done when

- Both fixtures show their BIOS settings in the PK-X01 viewer, grouped and named sensibly, without writing anything.
- Asset tags, serial numbers and passwords never appear in the UI, reports or fixtures.

## Session log

- 2026-12-04: package created (Phase 5).
- 2026-12-05: started. What PK-X01 delivered for HP and Dell, and what is missing (checked against `drivers/platform/x86/hp/hp-bioscfg/` and `dell/dell-wmi-sysman/`, torvalds/linux master, December 2026, and the attribute examples posted with the hp-bioscfg patches, LKML 2023-04):
  - Delivered: both devices are read by `read_devices()`, shown by `laptux bios` and the BIOS settings page, captured without `authentication/` and without settings named like serial numbers, asset or ownership tags and UUIDs.
  - Missing for HP: integers use `lower_bound`/`upper_bound`, not the ABI's `min_value`/`max_value`, so their range was lost. `Sure_Start` has `type` `sure-start` and would show as an empty setting: only the four documented types are settings. The `Secure Platform Management Key Endorsement Key` string carries key material and must be skipped, like any other key of that kind. HP also has `prerequisites` (a WMI query), `possible_values_size` and `elements_size`, which the viewer does not need. HP's `current_value` is world-readable.
  - Missing for Dell: every `current_value` (enumeration, integer, string) is 0600, so a user sees only names, options, limits and `default_value`. Dell adds `dell_modifier` and `dell_value_modifier` (dependency rules). Values such as `PrimAcUse` need words.
  - Missing for both: a long flat list is hard to read; settings need groups (battery and power, security, boot, ...).
  - Decision: no read of root-only values through the helper in this package. polkit binds one action, and so one message, to the helper's path, and that message says "change", so a read would need its own small program and action; recorded as a follow-up. The viewer shows the default value where the current one is hidden.
- 2026-12-05: attributes worth showing (names from the drivers' own examples, the KDE PowerDevil report on `dell-wmi-sysman` charge limits and Dell's attribute reference; exact sets differ per model):
  - Dell (`dell-wmi-sysman`, names are short, `display_name` is readable): battery `PrimaryBattChargeCfg` (Adaptive, Standard, ExpressCharge, PrimAcUse, Custom), `CustomChargeStart` (integer, 50–95), `CustomChargeStop` (55–100), `AdvBatteryChargeCfg`; power `AcPwrRcvry`, `BlockSleep`, `UsbPowerShare`; keyboard `KbdBacklightTimeoutAc`; network `WakeOnLan`; security `SecureBoot`, `TpmSecurity`; virtualization `Virtualization`, `VtForDirectIo`; secret `Asset`. On Latitudes `dell-laptop` also offers `charge_types` and the start/stop thresholds, writable through the generic backends.
  - HP (`hp-bioscfg`, names are the BIOS setup's own wording): `Battery Health Manager`, `Fast Charge`, `Backlit keyboard timeout`, `Wake On LAN`, `Secure Boot`, `TPM State`, `Virtualization Technology (VTx)`, `UEFI Boot Order` (ordered list), `HBMA Priority List`, `Save Custom Defaults`, `OS Recovery Agent URL`; secrets `Serial Number`, `Asset Tracking Number`, `Ownership Tag`, `UUID`, `System Board CT Number`, the SPM keys, `Password Minimum Length`.
  - Decisions: keyword groups in the generic viewer (security, boot, virtualization, network, ports and devices, battery and power, other) so every vendor benefits; a plugin hook `BIOS_SETTINGS` for a vendor's own value names and group corrections; reader fixes above; fixtures `hp/elitebook-840` and `dell/latitude-7440` with values as root reads them.
- 2026-12-05: done.
  - Reader fixes (`backends/generic/firmware_attributes.py`): HP's `lower_bound`/`upper_bound`, only the four documented types are settings (HP's `sure-start` is not), key material (`endorsementkey`, `signingkey`, `privatekey`) and service codes are secrets; the capture takes the bounds too.
  - Groups for every vendor: security, boot, virtualization, network, ports and devices, battery and power, other (`GROUPS`, keyword order tested, short words such as "lan" and "lid" left out). Settings are sorted by group, the GUI shows one group per section and hides empty ones while searching, the CLI prints group headers, the JSON has `group`.
  - Defaults: shown under a setting when its value is hidden or differs from the default; Dell users see them for every root-only value.
  - Plugin hook `BIOS_SETTINGS` (documented in the template, ARCHITECTURE and CONTRIBUTING): Dell names `PrimAcUse`, the `WakeOnLan` values and `AcPwrRcvry`'s `Last`.
  - Fixtures `dell/latitude-7440` (dell-wmi-sysman, `dell-laptop` charging; values as root reads them) and `hp/elitebook-840` (hp-bioscfg with an ordered list, HP ranges, Sure Start and secret settings with obvious placeholders). `tests/test_bios.py` now 22 tests, plus a Latitude class in `tests/test_dell.py`; 350 unit tests, GUI smoke 30/30, `id.po` 565/565. Screenshots of both BIOS pages checked.
  - Follow-up, not done: reading root-only values (Dell, ThinkPad) without `sudo` needs a separate small read program with its own polkit action and message; `dell_modifier` rules are not shown; changing BIOS settings still needs a SPEC.md decision.
