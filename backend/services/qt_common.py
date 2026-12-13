"""Shared Qt helpers: background workers and JSON-safe conversion."""
from __future__ import annotations

import logging
import traceback
from typing import Any, Callable

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal

log = logging.getLogger("oblivion.qt")


def jsonable(obj: Any) -> Any:
    """Convert to types QML handles well (dict/list/str/float/int/bool/None)."""
    if isinstance(obj, dict):
        return {str(k): jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [jsonable(v) for v in obj]
    if isinstance(obj, (str, bool)) or obj is None:
        return obj
    if isinstance(obj, int):
        # QML numbers are doubles; avoid overflow of qint32 for big byte counts
        return float(obj) if abs(obj) > 2**31 - 1 else obj
    if isinstance(obj, float):
        return obj
    return str(obj)


class _Carrier(QObject):
    done = Signal(object)
    failed = Signal(str)


class _Job(QRunnable):
    def __init__(self, fn: Callable[[], Any], carrier: _Carrier):
        super().__init__()
        self.fn, self.carrier = fn, carrier
        self.setAutoDelete(True)

    def run(self) -> None:  # noqa: D401 - Qt API
        try:
            self.carrier.done.emit(self.fn())
        except Exception as exc:  # report errors to the UI instead of crashing
            log.error("background job failed: %s\n%s", exc, traceback.format_exc())
            self.carrier.failed.emit(str(exc))


_alive: set[_Carrier] = set()


def run_async(fn: Callable[[], Any], on_done: Callable[[Any], None],
              on_error: Callable[[str], None] | None = None) -> None:
    carrier = _Carrier()
    _alive.add(carrier)

    def _ok(v):
        _alive.discard(carrier)
        on_done(v)

    def _err(msg):
        _alive.discard(carrier)
        if on_error:
            on_error(msg)

    carrier.done.connect(_ok)
    carrier.failed.connect(_err)
    QThreadPool.globalInstance().start(_Job(fn, carrier))
