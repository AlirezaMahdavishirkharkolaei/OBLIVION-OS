#!/usr/bin/env bash
# Install OBLIVION OS onto an existing Debian/KDE system (not required for the Live ISO).
# Copies the project to /opt/oblivion-os and installs launchers, session and themes.
# Requires root; asks for confirmation; never touches disks or bootloaders.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PREFIX="${PREFIX:-/opt/oblivion-os}"
[ "$(id -u)" -eq 0 ] || { echo "Run as root (sudo $0)"; exit 1; }
echo "Install OBLIVION OS to $PREFIX and register session, SDDM and Plymouth themes?"
read -r -p "Continue? [y/N] " ans; [[ "$ans" =~ ^[Yy]$ ]] || exit 1
mkdir -p "$PREFIX"
rsync -a --delete --exclude .git --exclude .venv --exclude live-build/build --exclude '__pycache__' "$ROOT/" "$PREFIX/"
install -m755 "$ROOT/packaging/bin/oblivion" /usr/bin/oblivion
install -m755 "$ROOT/packaging/bin/oblivion-session" /usr/bin/oblivion-session
install -Dm644 "$ROOT/packaging/applications/oblivion-os.desktop" /usr/share/applications/oblivion-os.desktop
install -Dm644 "$ROOT/packaging/xsessions/oblivion.desktop" /usr/share/xsessions/oblivion.desktop
mkdir -p /usr/share/sddm/themes /usr/share/plymouth/themes /usr/share/wallpapers
cp -r "$ROOT/branding/sddm/oblivion" /usr/share/sddm/themes/
cp -r "$ROOT/branding/plymouth/oblivion" /usr/share/plymouth/themes/
echo "Installed. Optional: set the SDDM theme in /etc/sddm.conf.d and run 'plymouth-set-default-theme -R oblivion'."
