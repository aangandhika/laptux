#!/bin/sh
# Build the Arch package of the current checkout as a normal user (makepkg refuses to run as root).
# From the repository root:
#   packaging/arch/build-arch.sh   ->  dist/laptux-<version>-<pkgrel>-any.pkg.tar.zst
# The dependencies in PKGBUILD must be installed first.
#
# PKGBUILD builds the release tarball, as the AUR does. Here the tarball comes from the checkout
# instead (uncommitted changes to tracked files included), under the release's file name so makepkg
# uses it rather than downloading, with its own checksum in a copy of PKGBUILD.
set -eu
VERSION=$(python3 -c 'import re;print(re.search(r"__version__ = \"(.+?)\"", open("laptux/__init__.py").read()).group(1))')
PKGVER=$(sed -n 's/^pkgver=//p' packaging/arch/PKGBUILD)
if [ "$VERSION" != "$PKGVER" ]; then
    echo "packaging/arch/PKGBUILD has pkgver $PKGVER, laptux/__init__.py has $VERSION" >&2
    exit 1
fi
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp packaging/arch/PKGBUILD packaging/arch/laptux.install "$work/"
tree=HEAD
# git stash create exits 1 when there is nothing to stash (git 2.56), so only call it for changes.
if ! git diff --quiet HEAD; then
    tree=$(git -c user.name=build -c user.email=build@localhost stash create)
fi
git archive --format=tar.gz --prefix="laptux-$PKGVER/" -o "$work/laptux-$PKGVER.tar.gz" "$tree"
sum=$(sha256sum "$work/laptux-$PKGVER.tar.gz" | cut -d' ' -f1)
sed -i "s/^sha256sums=.*/sha256sums=('$sum')/" "$work/PKGBUILD"
mkdir -p dist
dist=$(pwd)/dist
(cd "$work" && PKGDEST="$dist" makepkg --force --clean)
