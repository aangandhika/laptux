# Releasing

Releases follow [Semantic Versioning](https://semver.org/). While the version is below 1.0.0, minor releases may still contain breaking changes.

## Checklist

1. **Make sure `main` is green in CI** and `make check-release lint typecheck` passes locally. `check-release` is the release gate for translations: every language must be complete, not only Indonesian. The release workflow checks this again.
2. **Bump the version** everywhere it appears:
   - `lenovo_control/__init__.py` → `__version__`
   - `data/io.github.lenovocontrol.LenovoControl.metainfo.xml` → add a `<release version="X.Y.Z" date="YYYY-MM-DD">` entry at the top
   - `packaging/arch/PKGBUILD` → `pkgver` (reset `pkgrel=1`)
   - `packaging/rpm/lenovo-control.spec` → `Version`
3. **Update `CHANGELOG.md`.** Rename *Unreleased* to the new version, add today's date and update the comparison links at the bottom.
4. **Commit:** `chore(release): vX.Y.Z`.
5. **Tag and push:**

   ```bash
   git tag -a vX.Y.Z -m "Lenovo Control X.Y.Z"
   git push origin main vX.Y.Z
   ```

6. **Let the workflow publish.** The [release workflow](../.github/workflows/release.yml) runs the tests, builds the `.deb` and a source tarball, and publishes a GitHub release with the changelog section as release notes.
7. **Announce** the release in the README if it is notable, and tell the packagers for AUR or other distributions.
