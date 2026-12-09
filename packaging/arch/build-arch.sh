#!/bin/sh
# Build the Arch package as a normal user (makepkg refuses to run as root). From the repository root:
#   packaging/arch/build-arch.sh   ->  dist/laptux-<version>-<pkgrel>-any.pkg.tar.zst
# The dependencies in PKGBUILD must be installed first; or build and install at once with
#   cd packaging/arch && makepkg -si
set -eu
VERSION=$(python3 -c 'import re;print(re.search(r"__version__ = \"(.+?)\"", open("laptux/__init__.py").read()).group(1))')
PKGVER=$(sed -n 's/^pkgver=//p' packaging/arch/PKGBUILD)
if [ "$VERSION" != "$PKGVER" ]; then
    echo "packaging/arch/PKGBUILD has pkgver $PKGVER, laptux/__init__.py has $VERSION" >&2
    exit 1
fi
mkdir -p dist
(cd packaging/arch && PKGDEST="$PWD/../../dist" makepkg --force --clean)
