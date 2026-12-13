#!/usr/bin/env bash
# Install OBLIVION OS dependencies.
#   scripts/install-deps.sh --system   Debian 13: apt packages (needs sudo; asks first)
#   scripts/install-deps.sh --venv     any distro: Python venv in .venv (no root)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MODE="${1:---venv}"

DEB_PACKAGES=(
  python3 python3-psutil python3-yaml python3-pyte
  python3-pyside6.qtcore python3-pyside6.qtgui python3-pyside6.qtqml python3-pyside6.qtquick
  python3-pyside6.qtquickcontrols2 python3-pyside6.qtsvg
  qml6-module-qtquick qml6-module-qtquick-controls qml6-module-qtquick-layouts qml6-module-qtquick-shapes
  qml6-module-qtquick-window qml6-module-qtquick-templates qml6-module-qtqml-workerscript qml6-module-qtquick-effects
  libpam0g iproute2 network-manager espeak-ng nmap
)

case "$MODE" in
  --system)
    if ! grep -q '^ID=debian' /etc/os-release; then
      echo "--system targets Debian 13 (trixie). Use --venv on other distributions." >&2; exit 1
    fi
    echo "About to run: sudo apt-get install ${DEB_PACKAGES[*]}"
    read -r -p "Continue? [y/N] " ans
    [[ "$ans" =~ ^[Yy]$ ]] || { echo "Aborted."; exit 1; }
    sudo apt-get update
    sudo apt-get install -y "${DEB_PACKAGES[@]}"
    ;;
  --venv)
    python3 -m venv "$ROOT/.venv"
    "$ROOT/.venv/bin/pip" install --upgrade pip
    "$ROOT/.venv/bin/pip" install -r "$ROOT/requirements-dev.txt"
    echo "Done. Qt also needs system libraries (libegl1 libxkbcommon0 libxcb-cursor0 libfontconfig1)."
    ;;
  *) echo "usage: $0 [--system|--venv]" >&2; exit 2 ;;
esac
