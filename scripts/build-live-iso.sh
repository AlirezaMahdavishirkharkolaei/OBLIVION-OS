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
rsync -a --delete "$ROOT/live-build/auto" "$ROOT/live-build/config" "$WORK/"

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

# Offline voice: Vosk speech recognition (wheel) + small English and Persian models.
# Downloaded once into .cache/ and copied into the image; nothing is fetched at runtime.
CACHE="$ROOT/.cache/voice"
mkdir -p "$CACHE"
fetch() {  # fetch URL NAME: download into the cache unless already there
  [ -s "$CACHE/$2" ] && return 0
  curl -fL --retry 3 -o "$CACHE/$2.tmp" "$1" || return 1
  mv -f "$CACHE/$2.tmp" "$CACHE/$2"
}
VOSK_WHEEL="vosk-${VOSK_VERSION:-0.3.45}-py3-none-manylinux_2_12_x86_64.manylinux2010_x86_64.whl"
fetch "https://files.pythonhosted.org/packages/py3/v/vosk/$VOSK_WHEEL" "$VOSK_WHEEL" \
  || python3 -m pip download "vosk==${VOSK_VERSION:-0.3.45}" --no-deps --only-binary=:all: -d "$CACHE"
fetch "https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip" en.zip
fetch "https://alphacephei.com/vosk/models/vosk-model-small-fa-0.5.zip" fa.zip
VOICE="$WORK/config/includes.chroot/usr/share/oblivion-os/voice"
rm -rf "$VOICE"; mkdir -p "$VOICE"
for lang in en fa; do
  python3 - "$CACHE/$lang.zip" "$VOICE/$lang" <<'PY'
import sys, zipfile, os, shutil
src, dst = sys.argv[1], sys.argv[2]
with zipfile.ZipFile(src) as z:
    top = z.namelist()[0].split("/")[0]
    z.extractall(dst + ".tmp")
shutil.move(os.path.join(dst + ".tmp", top), dst)
os.rmdir(dst + ".tmp")
PY
done
mkdir -p "$APP/vendor" && cp "$CACHE"/vosk-*.whl "$APP/vendor/"
du -sh "$VOICE"/*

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
