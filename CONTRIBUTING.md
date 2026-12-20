# Contributing to Laptux

Thank you for helping! Contributions of every size are welcome, and you don't need a Lenovo laptop: the whole app, GUI included, runs against simulated machines.

This guide explains how to set up a development environment, the conventions we follow and how pull requests are reviewed. By participating you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md).

## Table of contents

- [Ways to contribute](#ways-to-contribute)
- [Reporting bugs and hardware results](#reporting-bugs-and-hardware-results)
- [Development setup](#development-setup)
- [Project layout](#project-layout)
- [Running tests and linters](#running-tests-and-linters)
- [Coding guidelines](#coding-guidelines)
- [Commit messages](#commit-messages)
- [Pull request process](#pull-request-process)
- [Adding hardware support](#adding-hardware-support)
- [Adding a vendor](#adding-a-vendor)
- [Translations](#translations)
- [Security issues](#security-issues)
- [Licensing of contributions](#licensing-of-contributions)

## Ways to contribute

- **Test on real hardware** and file a [hardware report](https://github.com/aangandhika/laptux/issues/new?template=hardware_report.yml). This is the most valuable contribution right now. `python3 tools/hardware_test.py` collects what a report needs and walks you through the checks; attach its `.tar.gz`.
- **Report bugs** or **suggest features** through the [issue forms](https://github.com/aangandhika/laptux/issues/new/choose).
- **Improve translations**, especially as a native speaker. See [docs/TRANSLATING.md](docs/TRANSLATING.md).
- **Improve the documentation**: typos, clearer explanations, distro-specific notes.
- **Write code**: fix an issue labelled [`good first issue`](https://github.com/aangandhika/laptux/labels/good%20first%20issue) or [`help wanted`](https://github.com/aangandhika/laptux/labels/help%20wanted), or add a hardware backend.
- **Package it** for your distribution.

Before you start on a large change, please open an issue first so we can agree on the approach. That avoids wasted work.

## Reporting bugs and hardware results

1. Search the [existing issues](https://github.com/aangandhika/laptux/issues) first.
2. Run `laptux report` and paste its output into the issue. It contains the model, BIOS, kernel, drivers and the values of every setting, and nothing personal such as serial numbers.
3. Describe what you expected and what happened. If relevant, also say what your laptop's Windows app (Lenovo Vantage, MSI Center, Armoury Crate, OMEN Gaming Hub, …) does.

## Development setup

### 1. Get the code

Fork the repository on GitHub, then:

```bash
git clone https://github.com/<your-user>/laptux.git
cd laptux
git remote add upstream https://github.com/aangandhika/laptux.git
```

### 2. Install the dependencies

| Distribution | Command |
|---|---|
| Debian / Ubuntu | `sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 gettext make` |
| Fedora | `sudo dnf install python3-gobject gtk4 libadwaita gettext make` |
| Arch | `sudo pacman -S python-gobject gtk4 libadwaita gettext make` |
| openSUSE | `sudo zypper install python3-gobject typelib-1_0-Gtk-4_0 typelib-1_0-Adw-1 gettext-runtime make` |

For linting and the headless GUI test you also need `ruff`, `shellcheck`, `xvfb` (or `xorg-server-xvfb`) and `dbus`. Install ruff with `pipx install ruff` or from your distribution.

### 3. Run from the source tree

Nothing has to be installed:

```bash
./bin/laptux-gui --demo                        # GUI, simulated IdeaPad Gaming 3
./bin/laptux-gui --demo-profile thinkpad-t14   # others: ideapad-legacy, legion-5, generic-only, msi-mainline, msi-dkms
./bin/laptux --demo status                      # CLI on the same simulated laptop
./bin/laptux-gui --demo --lang ar              # any language, e.g. right-to-left Arabic
```

Demo profiles live in `laptux/demo.py`. They build a fake `/sys`, `/proc` and `/etc` tree under `~/.cache/laptux/demo/`; add `--demo-reset` to start fresh.

Without `--demo`, the source checkout talks to your real hardware. Privileged changes then go through `pkexec ./bin/laptux-helper`. Polkit will ask for your password every time, because the installed policy only covers the installed helper path.

### 4. Secret scan before each commit (optional, recommended)

CI scans every push and pull request for keys, tokens and passwords with [gitleaks](https://github.com/gitleaks/gitleaks). The same scan can run before each commit, so a secret never becomes a commit at all. [Lefthook](https://github.com/evilmartians/lefthook) runs it from `lefthook.yml`. Install both tools once, into `~/.local/bin`, with the release checksums checked:

```bash
mkdir -p ~/.local/bin && cd "$(mktemp -d)"
# Linux x86_64. On an Apple silicon Mac: gitleaks_8.30.1_darwin_arm64.tar.gz and lefthook_2.2.4_MacOS_arm64
gl=gitleaks_8.30.1_linux_x64.tar.gz
lh=lefthook_2.2.4_Linux_x86_64
gh release download v8.30.1 -R gitleaks/gitleaks -p "$gl" -p gitleaks_8.30.1_checksums.txt
gh release download v2.2.4 -R evilmartians/lefthook -p "$lh" -p lefthook_checksums.txt
# Must print "OK" twice. On a Mac: shasum -a 256 --check
grep " $gl\$" gitleaks_8.30.1_checksums.txt | sha256sum --check
grep " $lh\$" lefthook_checksums.txt | sha256sum --check
tar -xzf "$gl" gitleaks
install -m 0755 gitleaks ~/.local/bin/gitleaks
install -m 0755 "$lh" ~/.local/bin/lefthook
```

On Windows: `winget install --id Gitleaks.Gitleaks --exact --version 8.30.1` and `winget install --id evilmartians.lefthook --exact --version 2.2.4`.

Then, once per clone, in the repository:

```bash
lefthook install
```

A commit that holds a secret is refused, and the value is printed redacted. Take the secret out of the commit instead of skipping the hook with `--no-verify`, and revoke it if it was pushed anywhere. Without gitleaks the hook refuses every commit and says how to install it.

## Project layout

```
laptux/          Python package (everything outside ui/ works without GTK)
├── core/                hardware-independent core
│   ├── sysfs.py         SysfsRoot: all file access, against a recorded tree in demo/tests
│   ├── features.py      the feature model (Feature, CommandFeature, kinds, tiers)
│   ├── model.py         the feature IDs, in display order
│   ├── registry.py      picks a backend per feature: matching vendor first, then generic
│   ├── plugins.py       the vendor plugin contract (Vendor) and discovery
│   ├── privileged.py    decides between direct writes and the helper
│   └── …                commands, device, state, prefs, doctor, demo, i18n, paths, summary
├── backends/generic/    standard kernel interfaces and desktop services, for every brand
├── vendors/<id>/        vendor plugins (vendors/lenovo/ and vendors/msi/ today)
├── helper/              privileged helper (pkexec / systemd)
├── cli/                 the laptux command line
└── ui/                  GTK 4 + libadwaita app, tray (StatusNotifierItem)
bin/                     launchers (laptux-gui, laptux, laptux-helper)
data/                    desktop file, AppStream, icon, polkit, systemd units
po/                      translations (*.po) and the template (laptux.pot)
packaging/               .deb build script, Arch PKGBUILD, RPM spec
tests/                   unit tests, GUI smoke test, fake tray host
tools/                   developer scripts (strings, screenshots, roadmap table, WSL wrapper)
docs/                    architecture, vendors/, hardware/, roadmap/, testing/, translating, releasing
```

[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) explains how these fit together.

## Running tests and linters

| Command | What it does |
|---|---|
| `make test` | Unit tests against all demo profiles. No hardware or display needed. |
| `make check` | Unit tests, plus translation coverage. Fails if Indonesian misses a string; other languages are reported only. |
| `make lint` | `ruff` on the Python code and `shellcheck` on the shell scripts |
| `make typecheck` | `mypy` on everything outside the GUI |
| `xvfb-run -a dbus-run-session python3 tests/gui_smoke.py` | Starts the real GUI headlessly, clicks through every page, drives the tray menu, closes to tray and quits |
| `make deb` | Builds the Debian package into `dist/` |
| `make screenshots` | Retakes every image in `docs/screenshots/` from demo mode. Needs Xvfb, the fonts Adwaita Sans and Noto (CJK, Devanagari, Arabic, Thai), and Pillow (`make venv`). |

CI runs all of these on every push and pull request. Please run `make check lint typecheck` locally before pushing.

## Coding guidelines

- **Python 3.11+.** CI tests 3.11 to 3.15. Use `from __future__ import annotations` in new modules.
- **Keep the core GTK-free.** Everything outside `laptux/ui/` must work with only the standard library, so the CLI and the helper run without a desktop.
- **All file access goes through `sysfs.path()` / `sysfs.read()` / `sysfs.write()`**, and external programs go through `commands.run()`. This keeps demo mode and the tests working.
- **Never block the GTK main loop.** Hardware reads and writes go through `Controller` / `run_in_thread`.
- **Style** is enforced by `ruff`, configured in `pyproject.toml`. Lines may be up to 120 characters.
- **User-facing text**: short, plain sentences in sentence case. Wrap it in `_()` (or `N_()` for constants) and use `{named}` placeholders, never string concatenation.
- **Tests**: new features and bug fixes come with tests. Add or extend a demo profile when you need new fake hardware.

## Commit messages

We use [Conventional Commits](https://www.conventionalcommits.org/):

```
<type>(<optional scope>): <summary in the imperative, max 72 chars>

<optional body: what and why, wrapped at 72 characters>

<optional footer, e.g. "Fixes #123">
```

| Type | Use for |
|---|---|
| `feat` | A new feature or hardware backend |
| `fix` | A bug fix |
| `docs` | Documentation only |
| `i18n` | Translations |
| `test` | Tests only |
| `refactor` | Code changes that neither fix a bug nor add a feature |
| `ci`, `build`, `chore` | CI, packaging, maintenance |

Examples: `feat(battery): support charge_types on Dell laptops`, `fix(tray): rebuild menu after language switch`, `i18n(ja): improve battery wording`.

## Pull request process

1. **Branch from `main`** with a descriptive name, such as `feat/legion-fan-curves`, `fix/tray-rtl` or `i18n/de-review`.
2. **Keep pull requests focused.** One topic per PR is easier to review and to revert.
3. **Fill in the pull request template.** Link the issue (`Fixes #123`), describe how you tested, and add screenshots for UI changes (light and dark if relevant).
4. **Make CI green.** Unit tests, translation check, lint, type check, GUI smoke test and the package build must pass.
5. **Update the docs.** Change the README, `docs/` and `CHANGELOG.md` (under *Unreleased*) when behaviour changes.
6. **Review.** A maintainer will review, usually within a week. Please respond to the comments, and push follow-up commits rather than force-pushing during review.
7. **Merge.** PRs are squash-merged, so the PR title should be a good Conventional Commit message. Maintainer PRs made of small Conventional Commits that each pass the tests are rebase-merged instead.

New user-visible strings must be translated into Indonesian in the same PR; CI fails otherwise. Other languages don't need to be done in the same PR. CI reports their coverage, and maintainers or translators complete every language before a release.

## Adding hardware support

1. **Find the kernel interface.** Prefer mainline sysfs attributes and standard D-Bus services over raw ACPI calls. [docs/vendors/](docs/vendors/) lists what is already used: [generic.md](docs/vendors/generic.md) for the standard interfaces, and one page per vendor plugin such as [lenovo.md](docs/vendors/lenovo.md) and [msi.md](docs/vendors/msi.md).
2. **Write a backend.** Standard interfaces go in `laptux/backends/generic/`; anything specific to one brand goes in its plugin, `laptux/vendors/<id>/`.
   - Subclass `Feature` (from `laptux.core.features`) for sysfs, or `CommandFeature` for an external tool or D-Bus service.
   - Use a feature ID from `laptux/core/model.py`.
   - Implement `available()`, `get()` and `set()`, plus `choices()` for choice settings.
   - Set `privileged`, `persist`, `needs_reboot`, `volatile` and `tier` correctly. Attributes of out-of-tree drivers are `experimental` and never `persist` (see the MSI plugin). Check the attribute itself in `available()`, not only its directory.
3. **Register it** in the `BACKENDS` table of its package. Vendor backends are tried before generic ones, and within a table the first available backend wins. A vendor plugin imports only from `laptux.core` and `laptux.backends.generic`. Vendor wording goes in the plugin's `LABELS`; a feature that no laptop of the brand should offer goes in `DISABLE`; quirks of one model (a note, a feature to hide, its own wording) go in the plugin's `devices.toml`. A check from `checks()` with a `url` also appears on the dashboard.
4. **Simulate the hardware** with a fixture in `tests/fixtures/sysfs/<vendor>/<name>/` (`manifest.toml` and `tree.toml`). `laptux report --capture` on a real laptop produces one; hand-made fixtures carry `synthetic = true`.
5. **Test it** in `tests/` for detection, reading, writing and validation, including rejected values.
6. **Update the docs**: the vendor page in `docs/vendors/` (or `generic.md`) and the hardware table in the README.

Rules for privileged code:

- The helper must never accept paths from the caller.
- Every value must be validated with `Feature.parse()` against what the hardware advertises.
- Settings that belong to the user's session (D-Bus as the user, gsettings, PipeWire) must stay `privileged = False`, so they never run as root.

## Adding a vendor

A vendor plugin gives a laptop brand what the standard interfaces do not cover. Often that is less than you think: charge thresholds, `platform_profile`, LED keyboard backlights and hwmon sensors already work through the generic backends. Check `laptux report` on the laptop, or the driver's documentation, before writing code. The [roadmap](docs/roadmap/README.md) lists the brands already planned, each as a work package with its sources.

1. **Read the driver.** The source of truth is the kernel documentation (`Documentation/admin-guide/laptops/`, `Documentation/wmi/devices/`) and the driver code of the kernel you target, not memory or forum posts. Write down every attribute, its values, and whether the driver is mainline or out-of-tree.
2. **Copy the template.** `cp -r laptux/vendors/_template laptux/vendors/<id>`, where `<id>` is the brand in lower case. The template is a working plugin; `tests/test_template.py` loads it on a fixture.
3. **Fill in `__init__.py`:**
   - `VENDOR`: the DMI `sys_vendor` prefixes (`cat /sys/class/dmi/id/sys_vendor`; use the values the kernel driver matches), the kernel modules and the minimum kernel.
   - `BACKENDS`: feature ID → backend classes. Use the IDs in `laptux/core/model.py`; a new ID needs an entry in SPEC.md §9 first.
   - `WRITE_MANIFEST`: one rule per file a backend writes, with the accepted values. The helper refuses everything else.
   - `LABELS` for the brand's own wording, `DISABLE` for generic features this brand must never offer, `BIOS_SETTINGS` for words and groups of the brand's BIOS settings in the read-only viewer.
4. **Write the backends** in `backends.py` (see "Adding hardware support" above for the rules). Attributes of out-of-tree drivers get `tier = EXPERIMENTAL` and stay non-persistent: users see them only after turning on Experimental features.
5. **Naming and diagnostics** in `support.py`: `describe_device()` (which DMI field holds the model), `MODULES`, and `checks()` for problems such as a driver that is not loaded. Give a check a `url` to your docs page and it also shows on the dashboard. List the driver's own sysfs files in `CAPTURE` so that `laptux report --capture` records them. Settings in `/sys/class/firmware-attributes` can subclass the generic `FirmwareAttributeToggle` (see the Samsung plugin).
6. **Per-model data** in `devices.toml`: product lines (`[[series]]`) and only the models you verified (`[[device]]`).
7. **A fixture** in `tests/fixtures/sysfs/<id>/<model>/`. On real hardware run `laptux report --capture DIR` and unpack the archive (`synthetic = false`). Without hardware, copy `generic/generic-only`, add the driver's attributes and set `synthetic = true`. Never include serial numbers, UUIDs or MAC addresses. Every fixture is also a demo profile: `./bin/laptux-gui --demo-profile <model>`.
8. **Tests** in `tests/test_<id>.py`: the plugin matches the DMI vendor, each backend reads, writes (through `laptux.helper`) and rejects values outside the hardware's choices, experimental backends stay hidden without the switch, and the naming and checks. `tests/test_msi.py` is a complete example.
9. **Docs:** `docs/vendors/<id>.md` from [`docs/vendors/_template.md`](docs/vendors/_template.md), the support table in README.md and README.id.md (verified, unverified or experimental), CHANGELOG.md, and Indonesian strings in `po/id.po`. A vendor is **unverified** until a real-hardware report is in `docs/hardware/<id>.md`.
10. Run `make check lint typecheck` and the GUI smoke test, then open a pull request.

## Translations

See [docs/TRANSLATING.md](docs/TRANSLATING.md). In short: `make pot`, edit `po/<lang>.po`, then check the result with `./bin/laptux-gui --demo --lang <lang>` and `make check`.

## Security issues

Please **don't** open public issues for security problems. Follow [SECURITY.md](SECURITY.md) instead.

## Licensing of contributions

Laptux is licensed under the [GPL-3.0-or-later](LICENSE). By submitting a contribution you agree that it is licensed under the same terms, and that you have the right to submit it.
