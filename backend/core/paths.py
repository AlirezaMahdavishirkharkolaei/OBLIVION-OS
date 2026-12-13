"""Filesystem locations used by OBLIVION OS.

Everything user-specific follows the XDG base directory spec so the
application behaves on a persistent Live USB (home on the persistence
partition) and on an installed system alike.
"""
from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIR = PROJECT_ROOT / "frontend"
QML_DIR = FRONTEND_DIR / "qml"
ASSETS_DIR = PROJECT_ROOT / "assets"
BRANDING_DIR = PROJECT_ROOT / "branding"
DOCS_DIR = PROJECT_ROOT / "docs"
DEFAULT_CONFIG = PROJECT_ROOT / "config" / "default.yaml"


def _xdg(var: str, fallback: str) -> Path:
    value = os.environ.get(var)
    if value and os.path.isabs(value):
        return Path(value)
    return Path.home() / fallback


def config_dir() -> Path:
    return _xdg("XDG_CONFIG_HOME", ".config") / "oblivion-os"


def data_dir() -> Path:
    return _xdg("XDG_DATA_HOME", ".local/share") / "oblivion-os"


def state_dir() -> Path:
    return _xdg("XDG_STATE_HOME", ".local/state") / "oblivion-os"


def ensure_dirs() -> None:
    for d in (config_dir(), data_dir(), state_dir(), data_dir() / "reports"):
        d.mkdir(parents=True, exist_ok=True)
        try:
            d.chmod(0o700)
        except OSError:
            pass
