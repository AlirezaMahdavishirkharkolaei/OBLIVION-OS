"""SQLite persistence for events, history and app usage.

One small database per user in ``~/.local/share/nyxor/nyxor.db``.
All queries are parameterised.
"""
from __future__ import annotations

import json
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Iterable

from . import paths

SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts REAL NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('info','ok','warning','critical')),
    source TEXT NOT NULL,
    message TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS scans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts REAL NOT NULL,
    tool TEXT NOT NULL,
    profile TEXT NOT NULL,
    target TEXT NOT NULL,
    authorized_by TEXT NOT NULL,
    exit_code INTEGER,
    duration REAL,
    output TEXT
);
CREATE TABLE IF NOT EXISTS ai_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts REAL NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS app_usage (
    app_id TEXT PRIMARY KEY,
    last_used REAL NOT NULL,
    count INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS evidence (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts REAL NOT NULL,
    case_name TEXT NOT NULL,
    path TEXT NOT NULL,
    sha256 TEXT,
    note TEXT,
    meta TEXT
);
"""


class Database:
    def __init__(self, path: Path | None = None):
        self.path = Path(path) if path else paths.data_dir() / "nyxor.db"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(str(self.path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.executescript(SCHEMA)
            cols = {r[1] for r in self._conn.execute("PRAGMA table_info(scans)")}
            if "data" not in cols:      # structured results (JSON), added in 0.3
                self._conn.execute("ALTER TABLE scans ADD COLUMN data TEXT")
            self._conn.commit()
        try:
            self.path.chmod(0o600)
        except OSError:
            pass

    def execute(self, sql: str, params: Iterable[Any] = ()) -> int:
        with self._lock:
            cur = self._conn.execute(sql, tuple(params))
            self._conn.commit()
            return cur.lastrowid or 0

    def query(self, sql: str, params: Iterable[Any] = ()) -> list[dict]:
        with self._lock:
            return [dict(r) for r in self._conn.execute(sql, tuple(params)).fetchall()]

    # ---- convenience helpers -------------------------------------------------
    def add_event(self, severity: str, source: str, message: str) -> int:
        if severity not in ("info", "ok", "warning", "critical"):
            severity = "info"
        return self.execute(
            "INSERT INTO events (ts, severity, source, message) VALUES (?,?,?,?)",
            (time.time(), severity, source[:64], message[:2000]),
        )

    def events(self, limit: int = 100) -> list[dict]:
        return self.query("SELECT * FROM events ORDER BY ts DESC LIMIT ?", (int(limit),))

    def add_scan(self, **kw: Any) -> int:
        return self.execute(
            "INSERT INTO scans (ts, tool, profile, target, authorized_by, exit_code, duration, output, data)"
            " VALUES (?,?,?,?,?,?,?,?,?)",
            (time.time(), kw["tool"], kw["profile"], kw["target"], kw["authorized_by"],
             kw.get("exit_code"), kw.get("duration"), (kw.get("output") or "")[:500_000],
             kw.get("data")),
        )

    def scans(self, limit: int = 50) -> list[dict]:
        return self.query(
            "SELECT id, ts, tool, profile, target, authorized_by, exit_code, duration FROM scans"
            " ORDER BY ts DESC LIMIT ?", (int(limit),))

    def scan(self, scan_id: int) -> dict | None:
        rows = self.query("SELECT * FROM scans WHERE id = ?", (int(scan_id),))
        return rows[0] if rows else None

    def touch_app(self, app_id: str) -> None:
        self.execute(
            "INSERT INTO app_usage (app_id, last_used, count) VALUES (?, ?, 1)"
            " ON CONFLICT(app_id) DO UPDATE SET last_used = excluded.last_used, count = count + 1",
            (app_id, time.time()),
        )

    def recent_apps(self, limit: int = 8) -> list[str]:
        return [r["app_id"] for r in self.query(
            "SELECT app_id FROM app_usage ORDER BY last_used DESC LIMIT ?", (int(limit),))]

    def add_ai_message(self, role: str, content: str) -> None:
        self.execute("INSERT INTO ai_history (ts, role, content) VALUES (?,?,?)",
                     (time.time(), role, content[:20000]))

    def clear_ai_history(self) -> None:
        self.execute("DELETE FROM ai_history")

    def add_evidence(self, case_name: str, path: str, sha256: str | None, note: str, meta: dict) -> int:
        return self.execute(
            "INSERT INTO evidence (ts, case_name, path, sha256, note, meta) VALUES (?,?,?,?,?,?)",
            (time.time(), case_name[:128], path, sha256, note[:2000], json.dumps(meta)),
        )

    def evidence(self, case_name: str | None = None) -> list[dict]:
        if case_name:
            return self.query("SELECT * FROM evidence WHERE case_name = ? ORDER BY ts", (case_name,))
        return self.query("SELECT * FROM evidence ORDER BY ts DESC")

    def close(self) -> None:
        with self._lock:
            self._conn.close()
