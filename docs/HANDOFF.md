# Handoff

Notes for the next agent session. Newest entry first. The order of authority is SPEC.md, then the active package file, then `docs/AUDIT.md`, then this file.

## 2026-12-03: Phase 1 (rename) in progress, waiting for the icon choice

PR #5 (Phase 0 follow-ups) was merged. Branch `refactor/f1-rename` holds the rename.

**Done**

- Every identity in `docs/AUDIT.md` §4.1 is renamed. The deb, RPM and Arch packages provide and replace `lenovo-control` and conflict with it, and the metainfo has `<replaces>` for the old App ID.
- Texts are now brand-neutral, and the SPEC §14 disclaimer appears in the About dialog, the Settings page and both READMEs.
- `po/id.po` is complete. The other 15 catalogs keep their translations and only miss the disclaimer, which the new gate reports without blocking.
- Version 0.2.0, with a CHANGELOG entry.
- The `.deb` root directory is now mode 0755.
- CI checks CRLF line endings, `100755` modes and `.deb` removal.
- SPEC §7 lists the exceptions of the `grep` check.

**Checks:** `make check lint typecheck deb` pass, the GUI smoke test passes 19/19, and the `grep` check finds only the allowed exceptions.

**Repository renamed:** the maintainer said "ya", and `aangandhika/lenovo-control` is now `aangandhika/laptux`.

- `origin` fetches from `https://github.com/aangandhika/laptux.git` and pushes over SSH to `git@github.com:aangandhika/laptux.git`.
- `git ls-remote` on the old URL still answers through GitHub's redirect.
- The description and topics are updated.

**Icon:** the maintainer asked for a mix of A and B: the bright laptop from A with a penguin head in the middle of the screen. Two variants are waiting for the choice: AB1 (a penguin rising from the bottom of the screen) and AB2 (a penguin head over one slider).

Earlier waiting point: a choice between three original icon drafts. They are kept outside the repo, under `%TEMP%\laptux-icons` on the maintainer's PC:

- A: three sliders on a laptop
- B: a penguin peeking over the laptop lid
- C: a penguin whose belly is the battery gauge

**Next**

1. Replace `data/icons/hicolor/scalable/apps/io.github.aangandhika.Laptux.svg` with the chosen icon (it still holds the old icon under the new name), and commit it.
2. Mark the PR ready and merge it once CI passes.
3. Phase 1 checkpoint: ask for an explicit "ya" before `gh repo rename laptux`. After the rename:
   - `git remote set-url origin https://github.com/aangandhika/laptux.git`
   - set the pushurl to `git@github.com:aangandhika/laptux.git`
   - check that `git ls-remote https://github.com/aangandhika/lenovo-control.git` still works
   - update the repo description and topics

## 2026-12-03: Phase 0 follow-ups (`chore/f0-followups`)

PR #4 (agent kit + Phase 0) was merged into `main`. The maintainer answered the Phase 0 questions, and SPEC.md now records the answers:

- **Tier:** the tier follows the interface, not the driver (§9, §11.3).
- **Katana GF66 12UE:** needs msi-ec DKMS (§11.3).
- **Translation gates:** Indonesian must be complete to merge; every language must be complete to release (§14).
- **Python:** minimum 3.11, CI tests 3.11 to 3.15 (§6). "Fedora 39+" is now "Fedora versi yang masih didukung" (§4).
- **Icon:** 3 original SVG options in Phase 1 for the maintainer to choose from (§7, §23).
- **Screenshots:** retaken in Phase 5 (§7).
- **`.deb`:** the root directory mode fix happens in Phase 1.
- **Merging:** the agent may merge its own PR once every check passes. Rebase-merge it with `--match-head-commit` (§19).

**Done in this branch**

- The 8 mypy errors are fixed; normal paths behave the same, and a write to a vanished attribute now raises `SysfsError` instead of `TypeError`. 2 tests added.
- mypy runs in the CI lint job with the pinned tools.
- `tools/extract_strings.py --check` blocks only on `po/id.po`. `--check --all` (`make check-release`, release workflow) blocks on every catalog. 1 test added.
- Python 3.11 minimum: CI matrix 3.11–3.15, Ruff `py311` without the 3.9 ignores, `zip(..., strict=False)` in two GUI spots, and package dependencies `python3 >= 3.11`.

**Checks:** `make lint typecheck check deb` pass, the GUI smoke test passes 19/19, and `make test` passes 47 tests.

**Next: Phase 1** (`refactor/f1-rename`, from `main` after this PR is merged). Follow SPEC §23 Phase 1 and the rename table in `docs/AUDIT.md` §4.1. Stop to show the maintainer 3 icon options, and again before `gh repo rename`.

## 2026-12-03: Phase 0 (preparation and audit) finished, waiting for approval

**Branch:** `chore/agent-kit`. It holds the agent kit plus Phase 0. The next phase starts only after the maintainer approves (SPEC §23).

**Done**

- Agent kit added: `SPEC.md`, `CLAUDE.md`, `.mcp.json`, `.claude/skills/`, `tools/wsl.ps1`.
- Environment checked (results in `docs/AUDIT.md` §2). The repo is registered in Orca.
- `.gitattributes` completed. The renormalize step changed nothing else.
- Tooling:
  - `Makefile`: `VENV`, `BUILD_DIR`, new targets `venv`, `typecheck` and `demo`; `deb` builds in `~/.cache/laptux-build/`.
  - `requirements-dev.txt` (ruff 0.17.6, mypy 2.4.1) and `[tool.mypy]` in `pyproject.toml`.
- `tools/wsl.ps1` bug fixed: Linux flags such as `-c`, `-e`, `-o`, `-p` and `-v` are now passed through.
- `docs/AUDIT.md` written: identities, feature mapping, helper gaps, versions, tests, CI, name check, MSI laptop, risks.

**Baseline** (from Windows through the wrapper)

| Check | Result |
|---|---|
| `make test` | 44 OK |
| `make check` | OK |
| Ruff | OK |
| `make typecheck` | 8 known errors in application code, left for Phase 1 |
| `make deb` | OK |
| ShellCheck and the GUI smoke test | not runnable until the apt packages below are installed |

**Waiting on the maintainer**

1. Install the system packages in WSL. In an Ubuntu terminal (`wsl -d Ubuntu-26.04`):

   ```bash
   sudo apt-get update
   sudo apt-get install -y --no-install-recommends python3-venv gir1.2-gtk-4.0 gir1.2-adw-1 gettext shellcheck xvfb desktop-file-utils
   ```

   Then, from Windows:

   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 make venv
   powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 make lint
   powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 xvfb-run -a dbus-run-session -- python3 tests/gui_smoke.py
   ```

   `make demo` should then open the GUI through WSLg.
2. Answer the Phase 0 questions in the PR (Python 3.11, the mypy fixes, the translation gate, the MSI/DKMS expectation).
3. Review and merge the PR. Agents never merge.

**Next: Phase 1** (`refactor/f1-rename`, branched from `main` after the merge)

1. Fix the 8 mypy errors (only if approved), so that `make typecheck` passes.
2. Apply the rename table in `docs/AUDIT.md` §4.1 in one PR. Keep the coupled items in §14 risk 6 together. Bump the version to 0.2.0.
3. Raise the minimum Python to 3.11 and update CI (CRLF and `100755` checks, mypy), if approved.
4. `make test lint typecheck check` must pass. The `grep` check in SPEC §7 must be clean.
5. Checkpoint: ask for an explicit "yes" before `gh repo rename laptux`.

**Verify the current state**

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 make test check
powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 make typecheck   # expect the 8 known errors
powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 make deb
```
