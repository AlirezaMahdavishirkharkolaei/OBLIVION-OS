#!/usr/bin/env bash
# Build the OBLIVION OS live ISO with Debian live-build.
#   scripts/build-live-iso.sh            build into live-build/build/, ISO copied to dist/
#   scripts/build-live-iso.sh --clean    remove the previous build tree first
# Environment: MIRROR=http://deb.debian.org/debian/  SKIP_CHECKS=1
# This script only writes inside the project directory. It never writes to disks or USB devices.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK="$ROOT/live-build/build"
DIST="$ROOT/dist"
MIRROR="${MIRROR:-http://deb.debian.org/debian/}"
SUDO=""; [ "$(id -u)" -eq 0 ] || SUDO="sudo"

if [ "${SKIP_CHECKS:-0}" != 1 ]; then
  "$ROOT/scripts/check-build.sh" || { echo "Pre-flight checks failed (SKIP_CHECKS=1 to override)."; exit 1; }
fi

if [ "${1:-}" = "--clean" ] && [ -d "$WORK" ]; then
  (cd "$WORK" && $SUDO lb clean --purge) || true
  $SUDO rm -rf "$WORK"
fi

mkdir -p "$WORK" "$DIST"
# Fresh copy of the live-build config
rsync -a --delete --exclude build "$ROOT/live-build/auto" "$ROOT/live-build/config" "$WORK/"

# Ship the application into the image at /opt/oblivion-os
APP="$WORK/config/includes.chroot/opt/oblivion-os"
mkdir -p "$APP"
rsync -a --delete \
  --exclude .git --exclude .venv --exclude live-build --exclude dist --exclude tests \
  --exclude '__pycache__' --exclude '.pytest_cache' --exclude 'docs/screenshots' \
  "$ROOT/" "$APP/"
# Default wallpaper for Plasma and SDDM
install -Dm644 "$ROOT/branding/wallpapers/earth-horizon-1920x1080.jpg" \
  "$WORK/config/includes.chroot/usr/share/wallpapers/OBLIVION/contents/images/1920x1080.jpg"

cd "$WORK"
$SUDO env MIRROR="$MIRROR" ./auto/config \
  --mirror-bootstrap "$MIRROR" --mirror-chroot "$MIRROR" --mirror-binary "$MIRROR"
$SUDO ./auto/build

iso="$(ls -t "$WORK"/*.iso 2>/dev/null | head -1 || true)"
[ -n "$iso" ] || { echo "Build finished without an ISO; see $WORK/build.log"; exit 1; }
stamp="$(date +%Y%m%d)"
out="$DIST/oblivion-os-$stamp-amd64.iso"
cp "$iso" "$out"
(cd "$DIST" && sha256sum "$(basename "$out")" > "$(basename "$out").sha256")
echo "ISO: $out"
echo "Next: scripts/verify-live-image.sh \"$out\" [--boot]"
