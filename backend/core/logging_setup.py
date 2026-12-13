"""Logging layer: rotating file log + console."""
from __future__ import annotations

import logging
import logging.handlers
import os

from . import paths


def setup_logging(verbose: bool = False) -> None:
    level = logging.DEBUG if verbose or os.environ.get("OBLIVION_DEBUG") else logging.INFO
    root = logging.getLogger()
    if any(getattr(h, "_oblivion", False) for h in root.handlers):
        return
    root.setLevel(level)
    fmt = logging.Formatter("%(asctime)s %(levelname)-7s %(name)s: %(message)s")
    console = logging.StreamHandler()
    console.setFormatter(fmt)
    console._oblivion = True  # type: ignore[attr-defined]
    root.addHandler(console)
    try:
        paths.state_dir().mkdir(parents=True, exist_ok=True)
        fh = logging.handlers.RotatingFileHandler(
            paths.state_dir() / "oblivion.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8"
        )
        fh.setFormatter(fmt)
        fh._oblivion = True  # type: ignore[attr-defined]
        root.addHandler(fh)
    except OSError as exc:  # read-only media etc.
        root.warning("File logging disabled: %s", exc)
