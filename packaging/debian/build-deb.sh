#!/usr/bin/env bash
# Build a .deb (Debian, Ubuntu, AnduinOS, Mint, Pop!_OS) without debhelper.
#   packaging/debian/build-deb.sh   ->  dist/laptux_<version>_all.deb
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")/../.."

VERSION=$(python3 -c 'import re;print(re.search(r"__version__ = \"(.+?)\"", open("laptux/__init__.py").read()).group(1))')
STAGE=$(mktemp -d)
# mktemp creates 0700; the root of the package must be 0755.
chmod 755 "$STAGE"
trap 'rm -rf "$STAGE"' EXIT

make --no-print-directory install DESTDIR="$STAGE" PREFIX=/usr >/dev/null
install -Dm644 data/polkit/50-laptux.rules "$STAGE/usr/share/doc/laptux/examples/50-laptux.rules"
install -Dm644 README.md "$STAGE/usr/share/doc/laptux/README.md"
install -Dm644 LICENSE "$STAGE/usr/share/doc/laptux/copyright"

mkdir -p "$STAGE/DEBIAN"
SIZE=$(du -sk "$STAGE/usr" | cut -f1)
cat > "$STAGE/DEBIAN/control" <<CONTROL
Package: laptux
Version: $VERSION
Section: utils
Priority: optional
Architecture: all
Maintainer: A. Andhika <44998582+aangandhika@users.noreply.github.com>
Homepage: https://github.com/aangandhika/laptux
Installed-Size: $SIZE
Depends: python3 (>= 3.11), python3-gi, gir1.2-gtk-4.0, gir1.2-adw-1 (>= 1.4), pkexec | policykit-1
Recommends: power-profiles-daemon | tuned-ppd, fwupd, fonts-noto-core, fonts-noto-cjk, gnome-shell-extension-appindicator | gnome-shell-extension-ubuntu-appindicators
Suggests: nvidia-prime
Description: Laptop control center for Linux
 A community-made control center for laptops on Linux. It reads and changes
 battery charge limits (Conservation mode, Rapid Charge, start/stop thresholds),
 can charge to full while the laptop is off, and changes power modes, keyboard
 backlight, Fn Lock, Always-on USB, fans and hybrid GPU mode. It shows battery
 health and diagnostics. Lenovo, MSI, ASUS, Dell, HP, Acer, Samsung, Huawei,
 HONOR, Framework and Gigabyte laptops are supported today. Not affiliated with
 any laptop manufacturer.
CONTROL

cat > "$STAGE/DEBIAN/postinst" <<'SCRIPT'
#!/bin/sh
set -e
if [ "$1" = configure ] && [ -d /run/systemd/system ]; then
    systemctl daemon-reload >/dev/null 2>&1 || true
    systemctl enable laptux-restore.service >/dev/null 2>&1 || true
    # Started now (it does nothing until it stops), so the next power off already finds it running.
    systemctl enable --now laptux-shutdown.service >/dev/null 2>&1 || true
fi
command -v gtk-update-icon-cache >/dev/null && gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor || true
exit 0
SCRIPT
cat > "$STAGE/DEBIAN/prerm" <<'SCRIPT'
#!/bin/sh
set -e
if [ "$1" = remove ] && [ -d /run/systemd/system ]; then
    systemctl disable laptux-restore.service >/dev/null 2>&1 || true
    systemctl disable --now laptux-shutdown.service >/dev/null 2>&1 || true
fi
exit 0
SCRIPT
cat > "$STAGE/DEBIAN/postrm" <<'SCRIPT'
#!/bin/sh
set -e
if [ "$1" = purge ]; then
    rm -rf /var/lib/laptux
fi
if [ -d /run/systemd/system ]; then systemctl daemon-reload >/dev/null 2>&1 || true; fi
exit 0
SCRIPT
chmod 755 "$STAGE/DEBIAN/postinst" "$STAGE/DEBIAN/prerm" "$STAGE/DEBIAN/postrm"

mkdir -p dist
dpkg-deb --root-owner-group --build "$STAGE" "dist/laptux_${VERSION}_all.deb"
