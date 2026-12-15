#!/usr/bin/env bash
# Build the NYXOR live ISO with Debian live-build.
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

# Ship the application into the image at /opt/nyxor
APP="$WORK/config/includes.chroot/opt/nyxor"
mkdir -p "$APP"
rsync -a --delete \
  --exclude .git --exclude .venv --exclude live-build --exclude dist --exclude tests \
  --exclude '__pycache__' --exclude '.pytest_cache' --exclude 'docs/screenshots' \
  "$ROOT/" "$APP/"
# Default wallpaper for Plasma and SDDM
install -Dm644 "$ROOT/branding/wallpapers/earth-horizon-1920x1080.jpg" \
  "$WORK/config/includes.chroot/usr/share/wallpapers/NYXOR/contents/images/1920x1080.jpg"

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
VOICE="$WORK/config/includes.chroot/usr/share/nyxor/voice"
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

# Natural, offline text-to-speech: Piper (neural) binary + one English and one Persian
# voice. espeak-ng stays in the image as a fallback. Nothing is fetched at runtime.
if [ "${SKIP_PIPER:-0}" != 1 ]; then
  PCACHE="$ROOT/.cache/piper"; mkdir -p "$PCACHE"
  PIPER_TGZ="piper_linux_x86_64.tar.gz"
  [ -s "$PCACHE/$PIPER_TGZ" ] || curl -fL --retry 5 -o "$PCACHE/$PIPER_TGZ.tmp" \
    "https://github.com/rhasspy/piper/releases/download/2023.11.14-2/$PIPER_TGZ" && mv -f "$PCACHE/$PIPER_TGZ.tmp" "$PCACHE/$PIPER_TGZ" 2>/dev/null || true
  rm -rf "$APP/piper"; mkdir -p "$APP/piper"
  tar -xzf "$PCACHE/$PIPER_TGZ" -C "$APP/piper" --strip-components=1
  VOICES_BASE="https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0"
  # Best-effort per voice: a missing/renamed voice must not fail the whole ISO build
  # (espeak-ng remains the fallback for any language without a Piper voice).
  pv() {  # pv LANG RELPATH FILE -> 0 if the voice is in place, 1 otherwise
    local d="$APP/piper/voices/$1"
    for ext in onnx onnx.json; do
      local f="$PCACHE/$3.$ext"
      if [ ! -s "$f" ]; then
        if ! { curl -fL --retry 5 -o "$f.tmp" "$VOICES_BASE/$2/$3.$ext" && mv -f "$f.tmp" "$f"; }; then
          echo "WARN: piper voice $3.$ext unavailable"; rm -f "$f.tmp"; return 1
        fi
      fi
    done
    mkdir -p "$d" && cp "$PCACHE/$3.onnx" "$PCACHE/$3.onnx.json" "$d/" && echo "piper voice $1: $3"
  }
  pv en "en/en_US/lessac/medium" "en_US-lessac-medium" || echo "WARN: no English Piper voice"
  pv fa "fa/fa_IR/amir/medium" "fa_IR-amir-medium" || pv fa "fa/fa_IR/gyro/medium" "fa_IR-gyro-medium" \
    || echo "WARN: no Persian Piper voice (espeak-ng will be used for Persian)"
  "$APP/piper/piper" --version 2>/dev/null || ls -la "$APP/piper" || true
  du -sh "$APP/piper" || true
fi

# Local language model: llama.cpp's llama-server (built from source, CPU, all x86-64
# variants so it uses AVX2/AVX-512 where present and still runs on older CPUs) and a
# GGUF model stored on the ISO itself (outside the squashfs, read at /run/live/medium).
LLM_CACHE="$ROOT/.cache/llm"
mkdir -p "$LLM_CACHE"
LLM_MODEL_URL="${LLM_MODEL_URL:-https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/main/Qwen3-4B-Instruct-2507-Q4_K_M.gguf}"
LLM_MODEL_FILE="$(basename "$LLM_MODEL_URL")"
if [ "${SKIP_LLM:-0}" != 1 ]; then
  [ -s "$LLM_CACHE/$LLM_MODEL_FILE" ] || { curl -fL --retry 5 -o "$LLM_CACHE/$LLM_MODEL_FILE.tmp" "$LLM_MODEL_URL" && mv "$LLM_CACHE/$LLM_MODEL_FILE.tmp" "$LLM_CACHE/$LLM_MODEL_FILE"; }
  head -c 4 "$LLM_CACHE/$LLM_MODEL_FILE" | grep -q GGUF || { echo "model download is not a GGUF file"; exit 1; }
  mkdir -p "$WORK/config/includes.binary/nyxor/models"
  ln -f "$LLM_CACHE/$LLM_MODEL_FILE" "$WORK/config/includes.binary/nyxor/models/" 2>/dev/null \
    || cp "$LLM_CACHE/$LLM_MODEL_FILE" "$WORK/config/includes.binary/nyxor/models/"

  LLAMA_TAG="${LLAMA_TAG:-$(curl -fsSL https://api.github.com/repos/ggml-org/llama.cpp/releases/latest | python3 -c 'import json,sys;print(json.load(sys.stdin)["tag_name"])')}"
  LLAMA_OUT="$LLM_CACHE/llama-$LLAMA_TAG"
  if [ ! -x "$LLAMA_OUT/llama-server" ]; then
    rm -rf "$LLM_CACHE/src" && git clone -q --depth 1 --branch "$LLAMA_TAG" https://github.com/ggml-org/llama.cpp "$LLM_CACHE/src"
    cmake -S "$LLM_CACHE/src" -B "$LLM_CACHE/src/build" -DCMAKE_BUILD_TYPE=Release \
      -DGGML_NATIVE=OFF -DGGML_BACKEND_DL=ON -DGGML_CPU_ALL_VARIANTS=ON -DBUILD_SHARED_LIBS=ON \
      -DLLAMA_CURL=OFF -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF -DLLAMA_BUILD_SERVER=ON \
      -DCMAKE_BUILD_RPATH='$ORIGIN' -DCMAKE_INSTALL_RPATH='$ORIGIN' >/dev/null
    cmake --build "$LLM_CACHE/src/build" --target llama-server -j "$(nproc)" >/dev/null
    rm -rf "$LLAMA_OUT" && mkdir -p "$LLAMA_OUT"
    cp -a "$LLM_CACHE/src/build/bin/llama-server" "$LLM_CACHE"/src/build/bin/*.so* "$LLAMA_OUT/"
    cp "$LLM_CACHE/src/LICENSE" "$LLAMA_OUT/LICENSE.llama.cpp"
    rm -rf "$LLM_CACHE/src"
  fi
  mkdir -p "$APP/llama/bin" && cp -a "$LLAMA_OUT"/. "$APP/llama/bin/"
  echo "$LLAMA_TAG $LLM_MODEL_FILE" > "$APP/llama/VERSION"
  "$APP/llama/bin/llama-server" --version 2>&1 | tail -2
fi

# Offline CVE database (NVD, every year) for version matching in Risk Analysis.
if [ "${SKIP_CVE:-0}" != 1 ]; then
  mkdir -p "$WORK/config/includes.chroot/usr/share/nyxor/cve"
  python3 "$ROOT/scripts/build-cve-db.py" "$WORK/config/includes.chroot/usr/share/nyxor/cve/nvd.sqlite" --cache "$ROOT/.cache/nvd"
  du -sh "$WORK/config/includes.chroot/usr/share/nyxor/cve/nvd.sqlite"
fi

cd "$WORK"
$SUDO env MIRROR="$MIRROR" ./auto/config \
  --mirror-bootstrap "$MIRROR" --mirror-chroot "$MIRROR" --mirror-binary "$MIRROR"
$SUDO ./auto/build

iso="$(ls -t "$WORK"/*.iso 2>/dev/null | head -1 || true)"
[ -n "$iso" ] || { echo "Build finished without an ISO; see $WORK/build.log"; exit 1; }
stamp="$(date +%Y%m%d)"
out="$DIST/nyxor-$stamp-amd64.iso"
cp "$iso" "$out"
(cd "$DIST" && sha256sum "$(basename "$out")" > "$(basename "$out").sha256")
echo "ISO: $out"
echo "Next: scripts/verify-live-image.sh \"$out\" [--boot]"
