"""Real shell sessions on a pseudo-terminal, emulated with pyte.

Each ``PtySession`` forks a login-less interactive shell on a new PTY.  The
output stream is fed to a pyte ``HistoryScreen`` (VT100/xterm emulation),
which gives us the screen grid, colours and scrollback.  Nothing here
simulates output: all text comes from the child process.
"""
from __future__ import annotations

import errno
import warnings
import fcntl
import html
import os
import pty
import signal
import struct
import termios

import pyte

# forkpty() in a threaded process is safe here because the child only execs
# (see PtySession.__init__); silence Python's generic warning about it.
warnings.filterwarnings("ignore", message=".*multi-threaded, use of forkpty.*", category=DeprecationWarning)

_FG = {
    "black": "#1b2733", "red": "#ff394f", "green": "#00e59b", "brown": "#ff9b42", "yellow": "#ffd166",
    "blue": "#3aa0ff", "magenta": "#c38bff", "cyan": "#00d9ff", "white": "#cfe6f0",
    "brightblack": "#4f6475", "brightred": "#ff6b7a", "brightgreen": "#5cffc0", "brightbrown": "#ffbf80",
    "brightyellow": "#ffe08a", "brightblue": "#7cc1ff", "brightmagenta": "#ddb8ff", "brightcyan": "#73e8ff",
    "brightwhite": "#eaf7fc",
}
DEFAULT_FG = "#cfe6f0"
DEFAULT_BG = "transparent"

KEY_SEQ = {
    "Up": "\x1b[A", "Down": "\x1b[B", "Right": "\x1b[C", "Left": "\x1b[D",
    "Home": "\x1b[H", "End": "\x1b[F", "PageUp": "\x1b[5~", "PageDown": "\x1b[6~",
    "Insert": "\x1b[2~", "Delete": "\x1b[3~", "Backspace": "\x7f", "Tab": "\t",
    "Backtab": "\x1b[Z", "Return": "\r", "Enter": "\r", "Escape": "\x1b",
    "F1": "\x1bOP", "F2": "\x1bOQ", "F3": "\x1bOR", "F4": "\x1bOS", "F5": "\x1b[15~", "F6": "\x1b[17~",
    "F7": "\x1b[18~", "F8": "\x1b[19~", "F9": "\x1b[20~", "F10": "\x1b[21~", "F11": "\x1b[23~", "F12": "\x1b[24~",
}


def _color(c: str, default: str) -> str:
    if c == "default":
        return default
    if c in _FG:
        return _FG[c]
    if len(c) == 6 and all(ch in "0123456789abcdefABCDEF" for ch in c):
        return "#" + c
    return default


def default_shell(configured: str = "") -> str:
    for cand in (configured, os.environ.get("SHELL", ""), "/bin/bash", "/bin/sh"):
        if cand and os.path.isabs(cand) and os.access(cand, os.X_OK):
            return cand
    return "/bin/sh"


def available_shells() -> list[str]:
    shells = []
    try:
        with open("/etc/shells") as fh:
            for line in fh:
                line = line.strip()
                if line and not line.startswith("#") and os.access(line, os.X_OK) and line not in shells:
                    shells.append(line)
    except OSError:
        pass
    return shells or [default_shell()]


class PtySession:
    def __init__(self, cols: int = 100, rows: int = 30, shell: str = "", scrollback: int = 2000,
                 cwd: str | None = None):
        self.cols, self.rows = cols, rows
        self.shell = default_shell(shell)
        self.screen = pyte.HistoryScreen(cols, rows, history=scrollback, ratio=0.5)
        self.screen.set_mode(pyte.modes.LNM)
        self.stream = pyte.ByteStream(self.screen)
        self.title = os.path.basename(self.shell)
        self.alive = False
        self.exit_code: int | None = None
        # Prepare everything before fork: the child only chdir()s and exec()s,
        # which keeps forkpty() safe even though the parent is multi-threaded.
        env = dict(os.environ)
        env.update({"TERM": "xterm-256color", "COLORTERM": "truecolor", "OBLIVION_TERMINAL": "1",
                    "COLUMNS": str(cols), "LINES": str(rows)})
        argv = [self.shell, "-i"]
        workdir = cwd or os.getcwd()
        self.pid, self.fd = pty.fork()
        if self.pid == 0:  # child
            try:
                os.chdir(workdir)
            except OSError:
                pass
            try:
                os.execve(self.shell, argv, env)
            except OSError:
                os._exit(127)
        self.alive = True
        fl = fcntl.fcntl(self.fd, fcntl.F_GETFL)
        fcntl.fcntl(self.fd, fcntl.F_SETFL, fl | os.O_NONBLOCK)
        self.resize(cols, rows)

    # ------------------------------------------------------------------ io
    def read_available(self) -> bool:
        """Read pending output; returns True if anything changed."""
        changed = False
        while True:
            try:
                data = os.read(self.fd, 65536)
            except BlockingIOError:
                break
            except OSError as exc:
                if exc.errno in (errno.EIO, errno.EBADF):
                    self._reap()
                break
            if not data:
                self._reap()
                break
            self.stream.feed(data)
            changed = True
        if self.screen.title:
            self.title = self.screen.title
        return changed

    def write(self, text: str) -> None:
        if not self.alive or not text:
            return
        data = text.encode("utf-8", errors="replace")
        while data:
            try:
                n = os.write(self.fd, data)
                data = data[n:]
            except BlockingIOError:
                continue
            except OSError:
                self._reap()
                return

    def send_key(self, key: str, text: str = "", ctrl: bool = False, alt: bool = False) -> None:
        if ctrl and len(text) == 1 and text.isalpha():
            self.write(chr(ord(text.lower()) - 96))
            return
        if ctrl and key and len(key) == 1 and key.isalpha():
            self.write(chr(ord(key.lower()) - 96))
            return
        seq = KEY_SEQ.get(key)
        if seq:
            self.write(("\x1b" if alt else "") + seq)
        elif text:
            self.write(("\x1b" if alt else "") + text)

    def paste(self, text: str) -> None:
        # bracketed paste if the application enabled it (mode 2004)
        if 2004 << 5 in self.screen.mode:
            self.write("\x1b[200~" + text + "\x1b[201~")
        else:
            self.write(text)

    def resize(self, cols: int, rows: int) -> None:
        cols, rows = max(int(cols), 20), max(int(rows), 5)
        self.cols, self.rows = cols, rows
        self.screen.resize(rows, cols)
        try:
            fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
        except OSError:
            pass

    def _reap(self) -> None:
        if not self.alive:
            return
        self.alive = False
        try:
            _, status = os.waitpid(self.pid, os.WNOHANG)
            self.exit_code = os.waitstatus_to_exitcode(status) if status else None
        except ChildProcessError:
            pass

    def close(self) -> None:
        if self.alive:
            try:
                os.kill(self.pid, signal.SIGHUP)
            except ProcessLookupError:
                pass
            self._reap()
        try:
            os.close(self.fd)
        except OSError:
            pass

    # -------------------------------------------------------------- render
    @staticmethod
    def _line_html(line, cols: int, cursor_x: int | None = None) -> str:
        parts = []
        cur_style = None
        buf = []
        for x in range(cols):
            ch = line[x]
            fg = _color(ch.fg, DEFAULT_FG)
            bg = _color(ch.bg, DEFAULT_BG)
            if ch.reverse:
                fg, bg = (bg if bg != "transparent" else "#05090d"), fg
            if cursor_x is not None and x == cursor_x:
                fg, bg = "#05090d", "#00d9ff"
            style = (fg, bg, ch.bold, ch.underscore, ch.italics)
            if style != cur_style:
                if buf:
                    parts.append(_span(cur_style, "".join(buf)))
                buf, cur_style = [], style
            buf.append(ch.data or " ")
        if buf:
            parts.append(_span(cur_style, "".join(buf).rstrip() if cur_style[1] == "transparent" else "".join(buf)))
        return "".join(parts)

    def render_html(self, show_cursor: bool = True) -> str:
        cols = self.screen.columns
        out = []
        for hline in self.screen.history.top:
            out.append(self._line_html(hline, cols))
        cy, cx = self.screen.cursor.y, self.screen.cursor.x
        for y in range(self.screen.lines):
            out.append(self._line_html(self.screen.buffer[y], cols,
                                       cx if (show_cursor and y == cy and not self.screen.cursor.hidden) else None))
        # trim trailing empty lines below cursor
        while len(out) > 1 and out[-1] == "" and len(out) - 1 > cy + len(self.screen.history.top):
            out.pop()
        return "<pre style='margin:0'>" + "<br>".join(out) + "</pre>"

    def plain_text(self) -> str:
        lines = ["".join(l[x].data for x in range(self.screen.columns)).rstrip() for l in self.screen.history.top]
        lines += [l.rstrip() for l in self.screen.display]
        return "\n".join(lines).rstrip() + "\n"


def _span(style, text: str) -> str:
    fg, bg, bold, under, ital = style
    if not text:
        return ""
    t = html.escape(text, quote=False).replace(" ", "&nbsp;")
    css = f"color:{fg};"
    if bg != "transparent":
        css += f"background-color:{bg};"
    if bold:
        css += "font-weight:bold;"
    if under:
        css += "text-decoration:underline;"
    if ital:
        css += "font-style:italic;"
    return f"<span style='{css}'>{t}</span>"
