#!/bin/sh
# Build the RPM from the current Git commit (uncommitted changes are left out). From the repository root:
#   packaging/rpm/build-rpm.sh   ->  dist/laptux-<version>-1.<dist>.noarch.rpm
# Needs git, make, gettext, rpm-build and systemd-rpm-macros (Fedora: dnf install those).
set -eu
VERSION=$(python3 -c 'import re;print(re.search(r"__version__ = \"(.+?)\"", open("laptux/__init__.py").read()).group(1))')
SPEC_VERSION=$(sed -n 's/^Version:[[:space:]]*//p' packaging/rpm/laptux.spec)
if [ "$VERSION" != "$SPEC_VERSION" ]; then
    echo "packaging/rpm/laptux.spec has version $SPEC_VERSION, laptux/__init__.py has $VERSION" >&2
    exit 1
fi
TOP=$(mktemp -d)
trap 'rm -rf "$TOP"' EXIT
mkdir -p "$TOP/SOURCES" dist
git archive --format=tar.gz --prefix="laptux-$VERSION/" -o "$TOP/SOURCES/laptux-$VERSION.tar.gz" HEAD
rpmbuild -bb --define "_topdir $TOP" packaging/rpm/laptux.spec
cp "$TOP"/RPMS/noarch/laptux-"$VERSION"-*.noarch.rpm dist/
