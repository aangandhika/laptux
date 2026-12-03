# Handoff

Notes for the next agent session. Newest entry first. The order of authority is SPEC.md, then the active package file, then `docs/AUDIT.md`, then this file.

## 2026-12-03: Phase 3 (Lenovo plugin) finished, waiting for approval of Phase 4

Branch `refactor/f3-lenovo-plugin`, PR #11. It is merged once CI passes; Phase 4 (MSI) starts only after the maintainer approves.

**Done (SPEC §23 Phase 3)**

- **Plugin:** `laptux/vendors/lenovo/` holds:
  - `__init__.py`: `VENDOR`, `BACKENDS`, `LABELS`, `WRITE_MANIFEST`;
  - `ideapad.py`: the VPC2004 backends;
  - `support.py`: naming, `MODULES`, `checks()`;
  - `devices.toml`.
  - Core has no brand names left: `core/device.py`, `core/doctor.py` and `core/report.py` call the optional plugin hooks (documented in `core/plugins.py` and docs/ARCHITECTURE.md).
- **`devices.toml`** (`core/devices.py`):
  - `[[series]]` keyword rules;
  - `[[device]]` with glob `match` on `product_name`, `product_version`, `product_family` and `board_name`;
  - `notes` (translated, extracted by `tools/extract_strings.py`), `disable` and `labels`.
  - One model so far: the IdeaPad Gaming 3 15ACH6 MUX note.
- **Labels:** generic wording is brand-neutral ("Long life", "Fast charging"). Lenovo gets "Conservation mode", "Rapid Charge" and the Fn+Q and Fn+Space hints through `LABELS`.
- **Parity:** `tests/test_lenovo_parity.py` covers every setting of `docs/AUDIT.md` §5 on the four Lenovo fixtures, plus the command backends outside demo mode. 118 tests; GUI smoke test 21/21.
- **Fix:** `custom` from `platform_profile_choices` is shown as a state and never offered. The kernel refuses it on `/sys/firmware/acpi/platform_profile`.
- **Fixture:** `legion-5` has the `lenovo-wmi-gamezone` modes from the kernel docs (`max-power` is marked in the manifest as a newer-model mode).
- **Docs:**
  - `docs/vendors/lenovo.md` (from `docs/HARDWARE.md`) and `docs/vendors/generic.md`;
  - ARCHITECTURE and CONTRIBUTING updated;
  - screenshots retaken.

**Notes for later**

- **Lenovo support status:** stays unverified until a real-hardware report lands in `docs/hardware/`. All Lenovo fixtures are `synthetic = true`.
- **Demo mode:** `CommandFeature` picks the first backend class whose ID is in the demo store. On `legion-5` the GPU mode values are envycontrol's, but the backend shown is `PrimeSelect`. This affects the demo only.
- **Phase 4 (MSI):**
  - the plugin;
  - fixtures for msi-ec mainline and DKMS;
  - the "Experimental features" switch (§11.5);
  - `docs/vendors/msi.md` and `docs/hardware/msi.md`, with the Katana GF66 12UE DKMS note (SPEC §11.3).
  - Use `docs/vendors/lenovo.md` as the model for the vendor page.

**Verify**

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 make check lint typecheck deb
powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 xvfb-run -a dbus-run-session -- python3 tests/gui_smoke.py
powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 python3 bin/laptux --demo --demo-profile legion-5 status
```

## 2026-12-03: Phase 2 (core, generic backends, helper, report) finished, waiting for approval of Phase 3

Branch `refactor/f2-core`, PR #10. It is merged once CI passes; Phase 3 starts only after the maintainer approves.

**Done (SPEC §23 Phase 2)**

- **Layout (§8):**
  - `laptux/core/`: `sysfs` (SysfsRoot, `LAPTUX_SYSFS_ROOT`, write guard), `features`, `model`, `registry`, `plugins`, `manifest`, `fixtures`, `report`, and the shared services.
  - `laptux/backends/generic/`, `laptux/vendors/lenovo/`, `laptux/helper/`, `laptux/cli/`, `laptux/ui/`.
- **Registry:** matching vendor plugins first, then generic. The Lenovo `conservation_mode` backend steps aside when the standard `charge_types` exists. The tier (`stable`/`experimental`) is on every backend.
- **IDs (§9):** they follow the SPEC. The thresholds are two features, written in a safe order (`registry.write_order`) by the CLI, the GUI, the helper and the restore service.
- **Helper (§10):** write manifests for generic and Lenovo; `sysfs.guarded()` checks the path segment by segment and that its real location stays inside `/sys`; trusted command mode; the environment root is ignored. Every refusal has a test.
- **Fixtures (§15):** `tests/fixtures/sysfs/<vendor>/<name>/` with `manifest.toml` and `tree.toml` (text, because of Windows paths). Five fixtures: four Lenovo and `generic-only`. Demo mode uses them, and `make install` ships them.
- **Generic §11.1:**
  - hwmon sensors: CLI, and the GUI refreshes them every 2 s while visible;
  - the backend diagnostics on the System page.
- **Report §11.4:**
  - `laptux report`, with `--json` and `--capture` (allow-list, redaction, fixture format);
  - `laptux list` shows the tier;
  - the CLI never loads GTK (tested).
- **Tests:** 90 unit tests, the GUI smoke test 20/20, probing under 300 ms per fixture.

**Left for later phases, on purpose**

- **The "Experimental features" switch** in Settings (§11.5, `ui.json` `experimental_features`) arrives in Phase 4 with the first experimental backends (msi-ec). The registry already filters the tier.
- **Phase 3 (Lenovo plugin):**
  - `devices.toml` and label overrides ("Conservation mode" for `battery.charge_mode`);
  - the Lenovo checks still in `core/doctor.py` move into the plugin;
  - `docs/vendors/lenovo.md` (from `docs/HARDWARE.md`);
  - parity tests for every feature in `docs/AUDIT.md`.
- **CI in an Ubuntu 26.04 container** (§15): CI still runs on the `ubuntu-24.04` runner, with install and removal of the `.deb`.

**Verify**

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 make check lint typecheck deb
powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 xvfb-run -a dbus-run-session -- python3 tests/gui_smoke.py
powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 python3 bin/laptux --demo report
```

## 2026-12-03: Phases 0 and 1 finished, waiting for approval of Phase 2

**State of `main`**

- **Phase 0:** the agent kit, the tooling and the audit (`docs/AUDIT.md`) are in place.
  - `tools/wsl.ps1` passes Linux flags through verbatim.
  - Make targets: `venv`, `typecheck`, `demo`, `check-release`. `deb` builds in `~/.cache/laptux-build/`.
- **Phase 0 follow-ups:**
  - mypy is clean and required in CI.
  - Translation gates: English is the source and default language and always complete. `po/id.po` must be complete to merge. Every catalog must be complete to release (`make check-release`).
  - Python 3.11 minimum; CI tests 3.11 to 3.15.
  - The maintainer's decisions are in SPEC.md.
- **Phase 1, identity:**
  - The code, packages, metadata and docs use the identity in SPEC.md §7.
  - Version 0.2.0.
  - The SPEC §14 disclaimer appears in the About dialog, the Settings page and both READMEs.
  - The icon is the maintainer's choice: a bright laptop with a penguin head in profile above a slider.
  - The `.deb` root directory is mode 0755.
  - CI checks CRLF line endings, `100755` modes and `.deb` removal.
  - The repository is `aangandhika/laptux`. Its topics and the app keywords name the laptop brands and the vendor apps that Laptux replaces.
- **Translations:** 15 catalogs other than `id` only miss the disclaimer. That is fine until the release gate.

**Local setup on the maintainer's PC**

- The repo is at `C:\Users\dhika\projects\laptux`. The WSL2 distro `Ubuntu-26.04` has the apt packages, and the venv is `~/.venvs/laptux`.
- `origin` fetches from `https://github.com/aangandhika/laptux.git` and pushes over SSH to `git@github.com:aangandhika/laptux.git`. Both settings, `remote.origin.pushurl` and `core.sshCommand` (Windows OpenSSH), are repo-local.
- The agent merges its own PR with `--rebase` once every check passes (SPEC §19).

**Screenshots:** every image in `docs/screenshots/` was retaken with `make screenshots` (`tools/screenshots.py`). In WSL it needs the fonts Adwaita Sans and Noto; on the maintainer's PC they were extracted without sudo into `~/.local/share/fonts/laptux-screens`. Retake them again in Phase 5.

**Next: Phase 2** (`refactor/f2-core`), after the maintainer approves (SPEC §23).

1. `SysfsRoot`, the feature model, the registry (vendor first, then generic), `write_manifest` and the new helper (SPEC §10).
2. Generic backends (§11.1), with the demo profiles converted into fixtures under `tests/fixtures/sysfs/`.
3. `laptux report` with `--capture` and redaction.

Lenovo must keep working at the end of the phase (the baseline tests pass).

**Verify the current state**

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 make check lint typecheck deb
powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 xvfb-run -a dbus-run-session -- python3 tests/gui_smoke.py
```
