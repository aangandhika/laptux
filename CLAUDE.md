# CLAUDE.md — Laptux

Laptux — laptop control center for Linux. Open source (GPL-3.0-or-later), any laptop brand. Formerly `lenovo-control`.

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
tests/fixtures/sysfs/<vendor>/    recorded sysfs trees + manifest.toml
docs/roadmap/packages/<ID>.md     work packages with status and session log
```

## Commands
<!-- Fill in during Phase 0 from the Makefile. Expected: make test, make lint, make typecheck, make deb, make demo.
     On Windows prefix each with: powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 -->

## Rules
- Feature IDs are vendor-neutral (`area.name`). Vendor-specific wording goes in label overrides.
- Registry order: matching vendor backend first, then generic.
- Vendor plugins import only from `core` and `backends.generic`, never from another vendor.
- All sysfs access goes through `SysfsRoot`.
- Privileged helper: the caller passes a feature ID and a value only, never a path. The helper resolves paths from manifests, keeps them inside `/sys`, validates values against hardware-reported choices, runs Python with `-I`, ignores environment variables and never uses `shell=True`.
- Never: raw EC writes, `acpi_call`, MSR/undervolt, loading or building kernel modules, telemetry.
- Features from out-of-tree drivers are `tier = "experimental"` and stay hidden until the user enables experimental features.
- Never mark a vendor or model `verified` without a real-hardware report in `docs/hardware/`. Synthetic fixtures carry `synthetic = true`.
- Fixtures and reports must never contain serial numbers, UUIDs or MAC addresses.
- Check PyGObject, GTK 4, libadwaita and kernel interface details with Context7 or the kernel docs before relying on them. Do not write APIs from memory.

## Git
- One branch per phase or package. Conventional Commits. Small commits, each with passing tests.
- Push and open PRs with `gh`. Never merge to `main`, never force-push `main`.
- Never rename or delete a GitHub repository without the user's explicit "yes" in the current session. Never create a repository named `lenovo-control`.

## Done means
Lint, typecheck and tests pass; docs updated; the package file's checklist and Log updated; `docs/HANDOFF.md` updated; branch pushed.
