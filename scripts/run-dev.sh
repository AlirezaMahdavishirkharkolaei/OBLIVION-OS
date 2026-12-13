#!/usr/bin/env bash
# Run the command center from the source tree (windowed by default).
#   scripts/run-dev.sh                    live data, 1920x1080 window
#   scripts/run-dev.sh --simulate         labelled synthetic metrics
#   scripts/run-dev.sh --size 1366x768    any extra args go to backend.app
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY=python3
[ -x "$ROOT/.venv/bin/python" ] && PY="$ROOT/.venv/bin/python"
cd "$ROOT"
if [ -z "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then
  echo "No display found. Use xvfb-run, or QT_QPA_PLATFORM=offscreen with --screenshots DIR." >&2
fi
exec "$PY" -m backend.app --windowed "$@"
