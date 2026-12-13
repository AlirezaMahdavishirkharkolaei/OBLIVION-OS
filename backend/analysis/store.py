"""Keeps the latest analysis result on disk so reports and questions survive restarts."""
from __future__ import annotations

import json

from ..core import paths


def _file():
    return paths.data_dir() / "last-analysis.json"


def save(analysis: dict) -> None:
    f = _file()
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(analysis, ensure_ascii=False))
    f.chmod(0o600)


def load() -> dict | None:
    try:
        return json.loads(_file().read_text())
    except (OSError, ValueError):
        return None
