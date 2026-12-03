#!/usr/bin/env bash
# Build a .deb (Debian, Ubuntu, AnduinOS, Mint, Pop!_OS) without debhelper.
#   packaging/debian/build-deb.sh   ->  dist/lenovo-control_<version>_all.deb
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")/../.."

VERSION=$(python3 -c 'import re;print(re.search(r"__version__ = \"(.+?)\"", open("lenovo_control/__init__.py").read()).group(1))')
STAGE=$(mktemp -d)
trap 'rm -rf "$STAGE"' EXIT

make --no-print-directory install DESTDIR="$STAGE" PREFIX=/usr >/dev/null
install -Dm644 data/polkit/50-lenovo-control.rules "$STAGE/usr/share/doc/lenovo-control/examples/50-lenovo-control.rules"
install -Dm644 README.md "$STAGE/usr/share/doc/lenovo-control/README.md"
install -Dm644 LICENSE "$STAGE/usr/share/doc/lenovo-control/copyright"

mkdir -p "$STAGE/DEBIAN"
SIZE=$(du -sk "$STAGE/usr" | cut -f1)
cat > "$STAGE/DEBIAN/control" <<CONTROL
Package: lenovo-control
Version: $VERSION
Section: utils
Priority: optional
Architecture: all
Maintainer: A. Andhika <44998582+aangandhika@users.noreply.github.com>
Homepage: https://github.com/aangandhika/lenovo-control
Installed-Size: $SIZE
Depends: python3 (>= 3.11), python3-gi, gir1.2-gtk-4.0, gir1.2-adw-1 (>= 1.4), pkexec | policykit-1
Recommends: power-profiles-daemon | tuned-ppd, fwupd, fonts-noto-core, fonts-noto-cjk, gnome-shell-extension-appindicator | gnome-shell-extension-ubuntu-appindicators
Suggests: nvidia-prime
Description: Battery, power and device settings for Lenovo laptops
 A community-made control center for Lenovo laptops on Linux, inspired by
 Lenovo Vantage: Conservation mode, Rapid Charge, charge thresholds, battery
 health, power modes, Fn Lock, Always-on USB, keyboard backlight, hybrid GPU
 status and diagnostics. Uses standard Linux kernel interfaces only.
 Not affiliated with Lenovo.
CONTROL

cat > "$STAGE/DEBIAN/postinst" <<'SCRIPT'
#!/bin/sh
set -e
if [ "$1" = configure ] && [ -d /run/systemd/system ]; then
    systemctl daemon-reload >/dev/null 2>&1 || true
    systemctl enable lenovo-control-restore.service >/dev/null 2>&1 || true
fi
command -v gtk-update-icon-cache >/dev/null && gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor || true
exit 0
SCRIPT
cat > "$STAGE/DEBIAN/prerm" <<'SCRIPT'
#!/bin/sh
set -e
if [ "$1" = remove ] && [ -d /run/systemd/system ]; then
    systemctl disable lenovo-control-restore.service >/dev/null 2>&1 || true
fi
exit 0
SCRIPT
cat > "$STAGE/DEBIAN/postrm" <<'SCRIPT'
#!/bin/sh
set -e
if [ "$1" = purge ]; then
    rm -rf /var/lib/lenovo-control
fi
if [ -d /run/systemd/system ]; then systemctl daemon-reload >/dev/null 2>&1 || true; fi
exit 0
SCRIPT
chmod 755 "$STAGE/DEBIAN/postinst" "$STAGE/DEBIAN/prerm" "$STAGE/DEBIAN/postrm"

mkdir -p dist
dpkg-deb --root-owner-group --build "$STAGE" "dist/lenovo-control_${VERSION}_all.deb"
