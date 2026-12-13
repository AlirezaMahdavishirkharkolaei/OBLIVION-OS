#!/usr/bin/env bash
# Install NYXOR onto an existing Debian/KDE system (not required for the Live ISO).
# Copies the project to /opt/nyxor and installs launchers, session and themes.
# Requires root; asks for confirmation; never touches disks or bootloaders.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PREFIX="${PREFIX:-/opt/nyxor}"
[ "$(id -u)" -eq 0 ] || { echo "Run as root (sudo $0)"; exit 1; }
echo "Install NYXOR to $PREFIX and register session, SDDM and Plymouth themes?"
read -r -p "Continue? [y/N] " ans; [[ "$ans" =~ ^[Yy]$ ]] || exit 1
mkdir -p "$PREFIX"
rsync -a --delete --exclude .git --exclude .venv --exclude live-build/build --exclude '__pycache__' "$ROOT/" "$PREFIX/"
install -m755 "$ROOT/packaging/bin/nyxor" /usr/bin/nyxor
install -m755 "$ROOT/packaging/bin/nyxor-session" /usr/bin/nyxor-session
install -Dm644 "$ROOT/packaging/applications/nyxor.desktop" /usr/share/applications/nyxor.desktop
install -Dm644 "$ROOT/packaging/xsessions/nyxor.desktop" /usr/share/xsessions/nyxor.desktop
mkdir -p /usr/share/sddm/themes /usr/share/plymouth/themes /usr/share/wallpapers
cp -r "$ROOT/branding/sddm/nyxor" /usr/share/sddm/themes/
cp -r "$ROOT/branding/plymouth/nyxor" /usr/share/plymouth/themes/
echo "Installed. Optional: set the SDDM theme in /etc/sddm.conf.d and run 'plymouth-set-default-theme -R nyxor'."
