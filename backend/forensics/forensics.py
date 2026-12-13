"""Digital forensics helpers - read-only by design.

Files are opened with ``O_RDONLY`` (plus ``O_NOATIME`` when permitted so
access times of evidence are not modified). Nothing in this module writes to
analysed paths; reports go to the user's data directory.
"""
from __future__ import annotations

import grp
import hashlib
import os
import pwd
import re
import stat
import time
from collections import Counter
from pathlib import Path

CHUNK = 1024 * 1024
MAX_LOG_LINES = 200_000


def _open_ro(path: str) -> int:
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    noatime = getattr(os, "O_NOATIME", 0)
    try:
        return os.open(path, flags | noatime)
    except PermissionError:
        return os.open(path, flags)  # O_NOATIME requires ownership


def hash_file(path: str, algorithms=("md5", "sha1", "sha256"), progress=None) -> dict:
    hashers = {a: hashlib.new(a) for a in algorithms}
    fd = _open_ro(path)
    total = os.fstat(fd).st_size
    done = 0
    try:
        with os.fdopen(fd, "rb", closefd=True) as fh:
            while chunk := fh.read(CHUNK):
                for h in hashers.values():
                    h.update(chunk)
                done += len(chunk)
                if progress:
                    progress(done, total)
    except Exception:
        raise
    return {a: h.hexdigest() for a, h in hashers.items()} | {"size": total}


def _fmt_ts(t: float) -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t))


def file_metadata(path: str) -> dict:
    st = os.lstat(path)
    try:
        owner = pwd.getpwuid(st.st_uid).pw_name
    except KeyError:
        owner = str(st.st_uid)
    try:
        group = grp.getgrgid(st.st_gid).gr_name
    except KeyError:
        group = str(st.st_gid)
    magic = ""
    if stat.S_ISREG(st.st_mode):
        try:
            fd = _open_ro(path)
            with os.fdopen(fd, "rb") as fh:
                magic = fh.read(16).hex(" ")
        except OSError:
            magic = ""
    return {
        "path": str(path), "size": st.st_size, "mode": stat.filemode(st.st_mode), "owner": owner,
        "group": group, "inode": st.st_ino, "links": st.st_nlink,
        "mtime": _fmt_ts(st.st_mtime), "atime": _fmt_ts(st.st_atime), "ctime": _fmt_ts(st.st_ctime),
        "type": "symlink" if stat.S_ISLNK(st.st_mode) else "directory" if stat.S_ISDIR(st.st_mode)
        else "file" if stat.S_ISREG(st.st_mode) else "special",
        "suid": bool(st.st_mode & stat.S_ISUID), "sgid": bool(st.st_mode & stat.S_ISGID),
        "magic_hex": magic, "file_type": guess_type(magic),
    }


_MAGIC = [
    ("7f 45 4c 46", "ELF executable"), ("25 50 44 46", "PDF document"), ("89 50 4e 47", "PNG image"),
    ("ff d8 ff", "JPEG image"), ("50 4b 03 04", "ZIP / Office / JAR archive"), ("1f 8b", "gzip archive"),
    ("47 49 46 38", "GIF image"), ("4d 5a", "DOS/Windows executable"), ("53 51 4c 69 74 65", "SQLite database"),
    ("fd 37 7a 58 5a", "xz archive"), ("42 5a 68", "bzip2 archive"), ("23 21", "script (shebang)"),
]


def guess_type(magic_hex: str) -> str:
    for sig, name in _MAGIC:
        if magic_hex.startswith(sig):
            return name
    return "unknown / text" if magic_hex else "n/a"


_SEV = [
    ("critical", re.compile(r"\b(crit(ical)?|emerg|alert|panic|segfault|oops)\b", re.I)),
    ("error", re.compile(r"\b(err(or)?|fail(ed|ure)?|denied|refused)\b", re.I)),
    ("warning", re.compile(r"\b(warn(ing)?|invalid|unauthori[sz]ed|timeout)\b", re.I)),
]
_IP = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")


def analyze_log(path: str, pattern: str = "") -> dict:
    """Count severities, top IPs, and return matching lines (read-only)."""
    sev = Counter()
    ips = Counter()
    matches = []
    rx = re.compile(re.escape(pattern), re.I) if pattern else None
    fd = _open_ro(path)
    with os.fdopen(fd, "r", errors="replace") as fh:
        for n, line in enumerate(fh):
            if n >= MAX_LOG_LINES:
                break
            level = "info"
            for name, r in _SEV:
                if r.search(line):
                    level = name
                    break
            sev[level] += 1
            ips.update(_IP.findall(line))
            if (rx and rx.search(line)) or (not rx and level in ("critical", "error")):
                if len(matches) < 500:
                    matches.append({"line_no": n + 1, "severity": level, "text": line.rstrip()[:400]})
    return {"lines": sum(sev.values()), "severity": dict(sev), "top_ips": ips.most_common(10),
            "matches": matches, "truncated": sum(sev.values()) >= MAX_LOG_LINES}


def timeline(directory: str, limit: int = 500) -> list[dict]:
    """MAC-time timeline of files below a directory (no recursion into symlinks)."""
    events = []
    base = Path(directory)
    count = 0
    for root, dirs, files in os.walk(base, followlinks=False):
        for name in files:
            p = os.path.join(root, name)
            try:
                st = os.lstat(p)
            except OSError:
                continue
            for kind, t in (("modified", st.st_mtime), ("accessed", st.st_atime), ("changed", st.st_ctime)):
                events.append({"ts": t, "time": _fmt_ts(t), "kind": kind, "path": p})
            count += 1
            if count >= limit:
                break
        if count >= limit:
            break
    events.sort(key=lambda e: e["ts"], reverse=True)
    return events[: limit * 3]


def render_case_report(case_name: str, items: list[dict]) -> str:
    lines = [f"# OBLIVION OS - Forensic Case Report: {case_name}", "",
             f"Generated: {_fmt_ts(time.time())}", "",
             "Analysis performed read-only; evidence was not modified by OBLIVION OS.", "",
             "| # | Added | Path | SHA-256 | Note |", "|---|---|---|---|---|"]
    for i, it in enumerate(items, 1):
        lines.append(f"| {i} | {_fmt_ts(it['ts'])} | `{it['path']}` | `{it.get('sha256') or '-'}` | {it.get('note') or ''} |")
    return "\n".join(lines) + "\n"
