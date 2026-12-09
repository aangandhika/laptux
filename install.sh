#!/usr/bin/env bash
# Laptux installer for Debian/Ubuntu (incl. AnduinOS, Mint, Pop!_OS),
# Fedora, Arch (incl. CachyOS, EndeavourOS, Manjaro) and openSUSE.
#
#   ./install.sh                  install (asks before allowing password-less use)
#   ./install.sh --passwordless   also let admin users change settings without a password
#   ./install.sh --cli-only       skip the GTK dependencies (laptux only)
#   ./install.sh --no-deps        do not touch the package manager
#   ./install.sh --uninstall      remove (add --purge to also delete saved settings)
set -euo pipefail

PREFIX=/usr
WITH_DEPS=1
CLI_ONLY=0
PASSWORDLESS=ask
UNINSTALL=0
PURGE=0

for arg in "$@"; do
    case "$arg" in
        --passwordless) PASSWORDLESS=yes ;;
        --no-passwordless) PASSWORDLESS=no ;;
        --cli-only) CLI_ONLY=1 ;;
        --no-deps) WITH_DEPS=0 ;;
        --uninstall) UNINSTALL=1 ;;
        --purge) PURGE=1 ;;
        --prefix=*) PREFIX="${arg#--prefix=}" ;;
        -h|--help) sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        *) echo "Unknown option: $arg" >&2; exit 2 ;;
    esac
done

if [ "$(id -u)" -ne 0 ]; then
    exec sudo -- "$0" "$@"
fi

cd "$(dirname "$(readlink -f "$0")")"

say() { printf '\033[1;32m==>\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m==>\033[0m %s\n' "$*" >&2; }

has() { command -v "$1" >/dev/null 2>&1; }

install_deps() {
    if has apt-get; then
        local pkexec_pkg=pkexec
        apt-cache show pkexec >/dev/null 2>&1 || pkexec_pkg=policykit-1
        local pkgs=(make python3 "$pkexec_pkg")
        [ "$CLI_ONLY" -eq 1 ] || pkgs+=(python3-gi gir1.2-gtk-4.0 gir1.2-adw-1)
        has msgfmt || pkgs+=(gettext)
        say "Installing dependencies with apt: ${pkgs[*]}"
        apt-get update -qq
        DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "${pkgs[@]}"
    elif has dnf; then
        local pkgs=(make python3 polkit gettext)
        [ "$CLI_ONLY" -eq 1 ] || pkgs+=(python3-gobject gtk4 libadwaita)
        say "Installing dependencies with dnf: ${pkgs[*]}"
        dnf install -y "${pkgs[@]}"
    elif has pacman; then
        local pkgs=(make python polkit gettext)
        [ "$CLI_ONLY" -eq 1 ] || pkgs+=(python-gobject gtk4 libadwaita)
        say "Installing dependencies with pacman: ${pkgs[*]}"
        pacman -S --needed --noconfirm "${pkgs[@]}"
    elif has zypper; then
        local pkgs=(make python3 polkit gettext-runtime)
        [ "$CLI_ONLY" -eq 1 ] || pkgs+=(python3-gobject python3-gobject-Gdk typelib-1_0-Gtk-4_0 typelib-1_0-Adw-1)
        say "Installing dependencies with zypper: ${pkgs[*]}"
        zypper --non-interactive install "${pkgs[@]}"
    else
        warn "Unknown package manager. Install these yourself: python3, PyGObject, GTK 4, libadwaita (>= 1.4), polkit/pkexec, make."
    fi
}

refresh_caches() {
    if has gtk-update-icon-cache; then
        gtk-update-icon-cache -q -t -f "$PREFIX/share/icons/hicolor" || true
    fi
    if has update-desktop-database; then
        update-desktop-database -q "$PREFIX/share/applications" || true
    fi
}

if [ "$UNINSTALL" -eq 1 ]; then
    say "Removing Laptux"
    if has systemctl; then
        systemctl disable laptux-restore.service >/dev/null 2>&1 || true
        systemctl disable --now laptux-shutdown.service >/dev/null 2>&1 || true
    fi
    make --no-print-directory uninstall PREFIX="$PREFIX"
    if [ "$PURGE" -eq 1 ]; then rm -rf /var/lib/laptux; fi
    if has systemctl; then systemctl daemon-reload 2>/dev/null || true; fi
    refresh_caches
    say "Done. Your battery settings stay in the laptop's firmware until you change them."
    exit 0
fi

[ "$WITH_DEPS" -eq 1 ] && install_deps
has make || { warn "'make' is required"; exit 1; }

say "Installing Laptux to $PREFIX"
make --no-print-directory install PREFIX="$PREFIX"

if has systemctl; then
    systemctl daemon-reload 2>/dev/null || true
    systemctl enable laptux-restore.service >/dev/null 2>&1 || true
    systemctl enable --now laptux-shutdown.service >/dev/null 2>&1 || true
fi
refresh_caches

if [ "$PASSWORDLESS" = ask ] && [ -t 0 ]; then
    printf 'Allow administrator users to change settings without typing a password (like the vendor apps on Windows)? [Y/n] '
    read -r answer || answer=y
    case "${answer:-y}" in [nN]*) PASSWORDLESS=no ;; *) PASSWORDLESS=yes ;; esac
fi
if [ "$PASSWORDLESS" = yes ]; then
    make --no-print-directory install-passwordless
    say "Password-less changes enabled for members of sudo/wheel/admin (rule in /etc/polkit-1/rules.d)."
fi

say 'Installed. Open "Laptux" from your app menu, or try:'
echo "      laptux            # overview"
echo "      laptux conservation on"
echo "      laptux doctor     # check drivers and conflicts"
