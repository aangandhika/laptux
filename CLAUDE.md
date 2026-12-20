# CLAUDE.md — Laptux

Laptux — laptop control center for Linux. Open source (GPL-3.0-or-later), any laptop brand.

## Read first
- `SPEC.md` is the source of truth and wins every conflict. Then the active package file in `docs/roadmap/packages/`, then `docs/AUDIT.md`, then `docs/HANDOFF.md`.
- Reply to the user in the language they write in. Code, comments, commits, PRs and public docs are in English. Keep `README.id.md` in sync with `README.md`.

## Environment
- On Linux: run `make` targets directly.
- On Windows (the maintainer's setup, started from Orca): edit files from Windows, but run every Linux command (tests, lint, typecheck, package builds, demo GUI) inside WSL2 through the wrapper:
  `powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 make test`
  The wrapper always targets the `Ubuntu-26.04` distro (the machine also has `docker-desktop`).
- Start of every session on Windows: `tools/wsl.ps1 uname -s` must print `Linux` (before the wrapper exists: `wsl -d Ubuntu-26.04 --exec uname -s`). If it doesn't, stop and tell the user.
- Line endings are LF everywhere (`.gitattributes`, `core.autocrlf=false`). Never write CRLF files.
- Git for Windows ignores the executable bit on disk: mark executables with `git add --chmod=+x <file>`.
- Never build `.deb` packages from `/mnt/c` (files there are always mode 777). The build target copies sources to `~/.cache/laptux-build/` first.
- WSL2 has no real laptop sysfs. Tests and demo mode read fixtures through `LAPTUX_SYSFS_ROOT`.
- If a command needs `sudo` with a password, print the command and ask the user to run it in an Ubuntu terminal (`wsl -d Ubuntu-26.04`).

## Layout
```
laptux/core/              feature model, registry, probing, state, SysfsRoot
laptux/backends/generic/  standard kernel interfaces and system services
laptux/vendors/<id>/      vendor plugins (+ devices.toml); _template/ for new vendors
laptux/helper/            privileged helper run via pkexec
laptux/cli/               CLI `laptux` (stdlib only, no GTK); GUI entry point is `laptux-gui`
laptux/ui/                GTK 4 + libadwaita
tests/fixtures/sysfs/<vendor>/<name>/  manifest.toml + tree.toml (recorded tree as text; core/fixtures.py builds it)
docs/roadmap/packages/<ID>.md     work packages with status and session log
```

## Commands
On Windows prefix each with `powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1`.
- `make venv`: create `~/.venvs/laptux` (`--system-site-packages`) with the tools pinned in `requirements-dev.txt`. Override with `VENV=...`.
- `make test`: unit tests (unittest, simulated sysfs, no hardware). `make check` adds the translation completeness check.
- `make lint`: Ruff + ShellCheck.
- `make typecheck`: mypy on the non-GUI code (config in `pyproject.toml`).
- `make deb`: builds in `~/.cache/laptux-build/` (`BUILD_DIR=...`), copies the package to `dist/`.
- `make demo`: GUI on a simulated laptop (WSLg on Windows). Pick one with `DEMO_ARGS="--demo-profile legion-5"`.
- GUI smoke test (needs GTK 4, libadwaita, Xvfb): `xvfb-run -a dbus-run-session -- python3 tests/gui_smoke.py`.
- `make screenshots`: retake `docs/screenshots/` from demo mode (Xvfb, the fonts Adwaita Sans and Noto, Pillow from the venv).

## Rules
- Feature IDs are vendor-neutral (`area.name`). Vendor-specific wording goes in label overrides.
- Registry order: matching vendor backend first, then generic.
- Vendor plugins import only from `core` and `backends.generic`, never from another vendor.
- All sysfs access goes through `SysfsRoot`.
- Privileged helper: the caller passes feature IDs and values only (plus `--experimental`, which only picks backends), never a path. The helper resolves paths from manifests, keeps them inside `/sys`, validates values against hardware-reported choices, runs Python with `-I`, ignores environment variables and never uses `shell=True`.
- Never: raw EC writes, `acpi_call`, MSR/undervolt, loading or building kernel modules, telemetry.
- Tier follows the interface, not the driver. Attributes that exist only in an out-of-tree driver (e.g. `/sys/devices/platform/msi-ec/*`) are `tier = "experimental"` and stay hidden until the user enables experimental features. Standard attributes such as `power_supply` thresholds stay `stable` even when an out-of-tree module provides them.
- Never mark a vendor or model `verified` without a real-hardware report in `docs/hardware/`. Synthetic fixtures carry `synthetic = true`.
- Fixtures and reports must never contain serial numbers, UUIDs or MAC addresses.
- Check PyGObject, GTK 4, libadwaita and kernel interface details with Context7 or the kernel docs before relying on them. Do not write APIs from memory.

## Git
- One branch per phase or package. Conventional Commits. Small commits, each with passing tests.
- Every commit passes the secret scan (`lefthook.yml` runs gitleaks; CI runs it too). Never skip it with `--no-verify` or `LEFTHOOK=0` for a finding: take the secret out of the commit. A clone without the hook gets it with `lefthook install` (CONTRIBUTING.md).
- Push and open PRs with `gh`. Once every check on the PR's head commit has passed, merge your own PR: `gh pr merge <n> --rebase --delete-branch --match-head-commit <sha>` (the maintainer's standing permission, SPEC §19). Never force-push `main`.
- Still stop for the maintainer before starting the next v1 phase.
- Never rename or delete a GitHub repository without the user's explicit "yes" in the current session.

## Done means
Lint, typecheck and tests pass; docs updated; the package file's checklist and Log updated; `docs/HANDOFF.md` updated; branch pushed.
