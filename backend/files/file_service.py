"""File system layer with safe operations.

* Deletion moves items to the freedesktop Trash (never ``rm -rf``).
* Operations refuse to touch system directories outside the user's home,
  /media, /mnt and /tmp.
* Names are validated; overwrites are refused.
"""
from __future__ import annotations

import os
import shutil
import stat
import time
import urllib.parse
from pathlib import Path

from ..utils.validation import safe_name

WRITABLE_ROOTS = [Path.home(), Path("/media"), Path("/mnt"), Path("/tmp"), Path("/run/media")]


def _within_writable(p: Path) -> bool:
    rp = p.resolve(strict=False)
    for root in WRITABLE_ROOTS:
        try:
            rp.relative_to(root.resolve())
            return True
        except ValueError:
            continue
    return False


def human_size(n: float | None) -> str:
    if n is None:
        return "N/A"
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(n) < 1024 or unit == "TB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def list_dir(path: str, show_hidden: bool = False) -> dict:
    p = Path(path).expanduser()
    try:
        entries = list(os.scandir(p))
    except (PermissionError, FileNotFoundError, NotADirectoryError) as exc:
        return {"path": str(p), "error": str(exc), "entries": []}
    out = []
    for e in entries:
        if not show_hidden and e.name.startswith("."):
            continue
        try:
            st = e.stat(follow_symlinks=False)
        except OSError:
            continue
        is_dir = e.is_dir(follow_symlinks=True) if e.is_symlink() else stat.S_ISDIR(st.st_mode)
        out.append({
            "name": e.name, "path": e.path, "is_dir": is_dir, "is_link": e.is_symlink(),
            "size": st.st_size, "size_h": "" if is_dir else human_size(st.st_size),
            "mode": stat.filemode(st.st_mode), "mtime": time.strftime("%Y-%m-%d %H:%M", time.localtime(st.st_mtime)),
        })
    out.sort(key=lambda x: (not x["is_dir"], x["name"].lower()))
    return {"path": str(p.resolve()), "parent": str(p.resolve().parent), "error": "", "entries": out,
            "writable": os.access(p, os.W_OK) and _within_writable(p)}


def search(root: str, query: str, limit: int = 200, max_seconds: float = 4.0) -> list[dict]:
    q = (query or "").lower().strip()
    if not q:
        return []
    out, start = [], time.monotonic()
    for r, dirs, files in os.walk(Path(root).expanduser(), followlinks=False):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("proc", "sys")]
        for name in dirs + files:
            if q in name.lower():
                full = os.path.join(r, name)
                out.append({"name": name, "path": full, "is_dir": os.path.isdir(full)})
                if len(out) >= limit:
                    return out
        if time.monotonic() - start > max_seconds:
            break
    return out


def make_dir(parent: str, name: str) -> tuple[bool, str]:
    ok, n = safe_name(name)
    if not ok:
        return False, n
    target = Path(parent) / n
    if not _within_writable(target):
        return False, "Refusing to write outside home, /media, /mnt or /tmp"
    try:
        target.mkdir(exist_ok=False)
    except OSError as exc:
        return False, str(exc)
    return True, str(target)


def rename(path: str, new_name: str) -> tuple[bool, str]:
    ok, n = safe_name(new_name)
    if not ok:
        return False, n
    src = Path(path)
    dst = src.with_name(n)
    if not (_within_writable(src) and _within_writable(dst)):
        return False, "Refusing to modify files outside writable locations"
    if dst.exists():
        return False, "A file with that name already exists"
    try:
        src.rename(dst)
    except OSError as exc:
        return False, str(exc)
    return True, str(dst)


def copy(path: str, dest_dir: str) -> tuple[bool, str]:
    src, dd = Path(path), Path(dest_dir)
    dst = dd / src.name
    if not _within_writable(dst):
        return False, "Destination is not a writable location"
    if dst.exists():
        return False, "Destination already exists"
    try:
        if src.is_dir() and not src.is_symlink():
            shutil.copytree(src, dst, symlinks=True)
        else:
            shutil.copy2(src, dst, follow_symlinks=False)
    except OSError as exc:
        return False, str(exc)
    return True, str(dst)


def trash_dir() -> Path:
    base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "Trash"
    (base / "files").mkdir(parents=True, exist_ok=True)
    (base / "info").mkdir(parents=True, exist_ok=True)
    return base


def move_to_trash(path: str) -> tuple[bool, str]:
    """freedesktop.org Trash spec (home trash)."""
    src = Path(path)
    if not src.exists() and not src.is_symlink():
        return False, "File not found"
    if not _within_writable(src) or src.resolve() == Path.home().resolve():
        return False, "Refusing to trash this location"
    t = trash_dir()
    name = src.name
    dst = t / "files" / name
    i = 1
    while dst.exists() or (t / "info" / f"{dst.name}.trashinfo").exists():
        dst = t / "files" / f"{src.stem}.{i}{src.suffix}"
        i += 1
    info = (f"[Trash Info]\nPath={urllib.parse.quote(str(src.resolve()))}\n"
            f"DeletionDate={time.strftime('%Y-%m-%dT%H:%M:%S')}\n")
    try:
        (t / "info" / f"{dst.name}.trashinfo").write_text(info)
        shutil.move(str(src), str(dst))
    except OSError as exc:
        return False, str(exc)
    return True, str(dst)


def storage_summary() -> list[dict]:
    from ..monitoring.system_monitor import disk_partitions
    return [{**d, "used_h": human_size(d["used"]), "total_h": human_size(d["total"])} for d in disk_partitions()]
