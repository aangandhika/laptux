# Releasing

Releases follow [Semantic Versioning](https://semver.org/). While the version is below 1.0.0, minor releases may still contain breaking changes.

## Checklist

1. **Make sure `main` is green in CI** and `make check-release lint typecheck` passes locally. `check-release` is the release gate for translations: every language must be complete, not only Indonesian. The release workflow checks this again.
2. **Bump the version** everywhere it appears:
   - `laptux/__init__.py` → `__version__`
   - `data/io.github.aangandhika.Laptux.metainfo.xml` → add a `<release version="X.Y.Z" date="YYYY-MM-DD">` entry at the top
   - `packaging/arch/PKGBUILD` → `pkgver` (reset `pkgrel=1`), and the same in `packaging/arch/.SRCINFO` (`pkgver`, `pkgrel`, and the version twice in `source`). Leave `sha256sums` alone: the tarball does not exist yet.
   - `packaging/rpm/laptux.spec` → `Version`
3. **Update `CHANGELOG.md`.** Rename *Unreleased* to the new version, add today's date and update the comparison links at the bottom.
4. **Commit:** `chore(release): vX.Y.Z`.
5. **Tag and push:**

   ```bash
   git tag -a vX.Y.Z -m "Laptux X.Y.Z"
   git push origin main vX.Y.Z
   ```

6. **Let the workflow publish.** The [release workflow](../.github/workflows/release.yml) runs the tests, builds the `.deb`, the `.rpm`, the Arch package and a source tarball, and publishes a GitHub release with the changelog section as release notes.
7. **Point the PKGBUILD at the new tarball.** Copy the checksum of `laptux-X.Y.Z.tar.gz` from the release's `SHA256SUMS` into `sha256sums` of `packaging/arch/PKGBUILD` and `packaging/arch/.SRCINFO`, and merge it as `chore(arch): sha256sums for vX.Y.Z`. Until then CI fails on `main`: its job "The AUR package builds from its published release" downloads the tarball and checks the sum.
8. **Update the AUR** (see [below](#aur)).
9. **Announce** the release in the README if it is notable, and tell the packagers of other distributions.

## AUR

`packaging/arch/PKGBUILD` is the AUR package `laptux`: it builds the release's source tarball. CI checks that `.SRCINFO` matches it (`makepkg --printsrcinfo`) and, once the version is released, builds it exactly as an AUR user would, then runs `namcap`.

Only the maintainer pushes to the AUR, by hand, from their own AUR account. No AUR key is kept in GitHub: whoever holds it can ship code to every user who updates.

**Once:** create an account on [aur.archlinux.org](https://aur.archlinux.org/register), make a key for it alone (`ssh-keygen -t ed25519 -f ~/.ssh/aur`), add the public key under *My Account*, and tell SSH to use it:

```
Host aur.archlinux.org
  IdentityFile ~/.ssh/aur
  User aur
```

**Each release** (after step 7):

```bash
git clone ssh://aur@aur.archlinux.org/laptux.git aur-laptux   # the first time; later: git -C aur-laptux pull
cp packaging/arch/PKGBUILD packaging/arch/laptux.install packaging/arch/.SRCINFO aur-laptux/
cd aur-laptux
git add PKGBUILD laptux.install .SRCINFO
git commit -m "Update to X.Y.Z"
git push
```

The first push creates the package page, <https://aur.archlinux.org/packages/laptux>.
