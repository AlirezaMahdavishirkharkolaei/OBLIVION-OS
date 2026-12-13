"""Terminal bridge: multiple independent PTY sessions for the QML terminal."""
from __future__ import annotations

import itertools
import logging
import os
from pathlib import Path

from PySide6.QtCore import QObject, QSocketNotifier, QTimer, Signal, Slot

from ..terminal.pty_session import PtySession, available_shells, default_shell

log = logging.getLogger("oblivion.terminal")


class TerminalBridge(QObject):
    sessionUpdated = Signal(int)
    sessionClosed = Signal(int, int)       # id, exit code (-1 unknown)
    titleChanged = Signal(int, str)

    def __init__(self, config):
        super().__init__()
        self._config = config
        self._ids = itertools.count(1)
        self._sessions: dict[int, PtySession] = {}
        self._notifiers: dict[int, QSocketNotifier] = {}
        self._dirty: set[int] = set()
        self._flush = QTimer(self)
        self._flush.setInterval(33)        # ~30 fps max repaint rate
        self._flush.timeout.connect(self._emit_dirty)
        self._flush.start()

    def _emit_dirty(self):
        for sid in list(self._dirty):
            self.sessionUpdated.emit(sid)
        self._dirty.clear()

    @Slot(str, int, int, result=int)
    def create(self, shell="", cols=100, rows=30):
        sid = next(self._ids)
        try:
            s = PtySession(cols, rows, shell or self._config.get("terminal.shell", ""),
                           int(self._config.get("terminal.scrollback_lines", 2000)), cwd=str(Path.home()))
        except OSError as exc:
            log.error("cannot start shell: %s", exc)
            return -1
        self._sessions[sid] = s
        n = QSocketNotifier(s.fd, QSocketNotifier.Type.Read, self)
        n.activated.connect(lambda *_a, sid=sid: self._on_ready(sid))
        self._notifiers[sid] = n
        return sid

    def _on_ready(self, sid):
        s = self._sessions.get(sid)
        if not s:
            return
        old_title = s.title
        if s.read_available():
            self._dirty.add(sid)
        if s.title != old_title:
            self.titleChanged.emit(sid, s.title)
        if not s.alive:
            n = self._notifiers.pop(sid, None)
            if n:
                n.setEnabled(False)
            self._dirty.add(sid)
            self.sessionClosed.emit(sid, s.exit_code if s.exit_code is not None else -1)

    @Slot(int, result=str)
    def html(self, sid):
        s = self._sessions.get(sid)
        return s.render_html() if s else ""

    @Slot(int, result=str)
    def plainText(self, sid):
        s = self._sessions.get(sid)
        return s.plain_text() if s else ""

    @Slot(int, result=str)
    def title(self, sid):
        s = self._sessions.get(sid)
        return s.title if s else ""

    @Slot(int, result=bool)
    def alive(self, sid):
        s = self._sessions.get(sid)
        return bool(s and s.alive)

    @Slot(int, str, str, bool, bool)
    def sendKey(self, sid, key, text, ctrl, alt):
        s = self._sessions.get(sid)
        if s:
            s.send_key(key, text, ctrl, alt)

    @Slot(int, str)
    def write(self, sid, text):
        s = self._sessions.get(sid)
        if s:
            s.write(text)

    @Slot(int, str)
    def paste(self, sid, text):
        s = self._sessions.get(sid)
        if s:
            s.paste(text)

    @Slot(int, int, int)
    def resize(self, sid, cols, rows):
        s = self._sessions.get(sid)
        if s and (cols != s.cols or rows != s.rows):
            s.resize(cols, rows)
            self._dirty.add(sid)

    @Slot(int)
    def close(self, sid):
        s = self._sessions.pop(sid, None)
        n = self._notifiers.pop(sid, None)
        if n:
            n.setEnabled(False)
            n.deleteLater()
        if s:
            s.close()

    @Slot(result="QVariant")
    def shells(self):
        shells = available_shells()
        default = default_shell(self._config.get("terminal.shell", ""))
        return [default] + [s for s in shells if s != default]

    @Slot(int, result="QVariant")
    def commandHistory(self, limit=200):
        """Last commands from the user's shell history file (read-only)."""
        hist = Path(os.environ.get("HISTFILE") or Path.home() / ".bash_history")
        try:
            lines = [l for l in hist.read_text(errors="replace").splitlines() if l and not l.startswith("#")]
        except OSError:
            return []
        seen, out = set(), []
        for l in reversed(lines):
            if l not in seen:
                seen.add(l)
                out.append(l)
            if len(out) >= limit:
                break
        return out

    def shutdown(self):
        for sid in list(self._sessions):
            self.close(sid)
