"""Installed application detection from freedesktop .desktop files."""
from __future__ import annotations

import configparser
import os
import shlex
from pathlib import Path

CATEGORY_MAP = {
    "Security": "Security", "Network": "Network", "System": "System", "Development": "Development",
    "Utility": "Utilities", "Office": "Office", "Graphics": "Graphics", "AudioVideo": "Multimedia",
    "Settings": "Settings", "Education": "Education", "Game": "Games",
}


def app_dirs() -> list[Path]:
    dirs = [Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "applications"]
    for d in (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":"):
        dirs.append(Path(d) / "applications")
    dirs.append(Path("/var/lib/flatpak/exports/share/applications"))
    return dirs


def parse_desktop_file(path: Path) -> dict | None:
    cp = configparser.ConfigParser(interpolation=None, strict=False)
    try:
        cp.read(path, encoding="utf-8")
    except (configparser.Error, OSError, UnicodeDecodeError):
        return None
    if "Desktop Entry" not in cp:
        return None
    e = cp["Desktop Entry"]
    if e.get("Type") != "Application" or e.get("NoDisplay", "").lower() == "true" or e.get("Hidden", "").lower() == "true":
        return None
    exec_line = e.get("Exec", "")
    if not exec_line:
        return None
    cats = [c for c in e.get("Categories", "").split(";") if c]
    category = next((CATEGORY_MAP[c] for c in cats if c in CATEGORY_MAP), "Other")
    return {
        "id": path.stem, "name": e.get("Name", path.stem), "comment": e.get("Comment", ""),
        "exec": exec_line, "icon": e.get("Icon", ""), "category": category,
        "terminal": e.get("Terminal", "false").lower() == "true", "file": str(path),
    }


def installed_apps() -> list[dict]:
    seen: dict[str, dict] = {}
    for d in app_dirs():
        if not d.is_dir():
            continue
        for f in d.rglob("*.desktop"):
            if f.stem in seen:
                continue
            info = parse_desktop_file(f)
            if info:
                seen[f.stem] = info
    return sorted(seen.values(), key=lambda a: a["name"].lower())


def exec_to_argv(exec_line: str) -> list[str]:
    """Convert a desktop Exec line to argv, dropping field codes (%f, %U ...)."""
    try:
        parts = shlex.split(exec_line)
    except ValueError:
        return []
    out = []
    for p in parts:
        if len(p) == 2 and p.startswith("%"):
            continue
        out.append(p.replace("%%", "%"))
    return out
