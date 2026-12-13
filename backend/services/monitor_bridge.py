"""System monitor bridge: periodic snapshots + history for graphs."""
from __future__ import annotations

import os
import signal
from collections import deque

import psutil
from PySide6.QtCore import QObject, Property, Signal, Slot, QTimer

from ..monitoring import system_monitor as sm
from .qt_common import jsonable, run_async


class MonitorBridge(QObject):
    updated = Signal()

    def __init__(self, config, simulation: bool):
        super().__init__()
        self._sampler = sm.make_sampler(simulation)
        n = int(config.get("monitoring.history_points", 60))
        self._hist = {k: deque([0.0] * n, maxlen=n) for k in ("cpu", "mem", "up", "down", "disk_r", "disk_w")}
        self._snap: dict = {}
        self._timer = QTimer(self)
        self._timer.setInterval(max(int(config.get("monitoring.interval_ms", 1000)), 250))
        self._timer.timeout.connect(self._tick)
        self._timer.start()
        self._tick()

    def _tick(self):
        s = self._sampler.sample().to_dict()
        self._snap = s
        for key, field in (("cpu", "cpu_percent"), ("mem", "mem_percent"), ("up", "net_up_bps"),
                           ("down", "net_down_bps"), ("disk_r", "disk_read_bps"), ("disk_w", "disk_write_bps")):
            v = s.get(field)
            self._hist[key].append(float(v) if v is not None else 0.0)
        self.updated.emit()

    def snapshot_dict(self) -> dict:
        return dict(self._snap)

    @Property("QVariant", notify=updated)
    def snapshot(self):
        return jsonable(self._snap)

    @Property("QVariant", notify=updated)
    def cpuHistory(self):
        return list(self._hist["cpu"])

    @Property("QVariant", notify=updated)
    def memHistory(self):
        return list(self._hist["mem"])

    @Property("QVariant", notify=updated)
    def upHistory(self):
        return list(self._hist["up"])

    @Property("QVariant", notify=updated)
    def downHistory(self):
        return list(self._hist["down"])

    @Property("QVariant", notify=updated)
    def diskReadHistory(self):
        return list(self._hist["disk_r"])

    @Property("QVariant", notify=updated)
    def diskWriteHistory(self):
        return list(self._hist["disk_w"])

    @Property(bool, constant=True)
    def simulated(self):
        return self._sampler.source == "simulation"

    @Slot(str, result="QVariant")
    def processes(self, sort_by="cpu"):
        return jsonable(sm.top_processes(80, sort_by))

    @Slot(result="QVariant")
    def hardware(self):
        return jsonable(sm.hardware_info())

    @Slot(result="QVariant")
    def partitions(self):
        return jsonable(sm.disk_partitions())

    @Slot(result="QVariant")
    def sensors(self):
        out = []
        try:
            for name, entries in (psutil.sensors_temperatures() or {}).items():
                for e in entries:
                    out.append({"chip": name, "label": e.label or name, "current": e.current,
                                "high": e.high, "critical": e.critical})
        except (AttributeError, OSError):
            pass
        return jsonable(out)

    @Slot(int, result=str)
    def terminateProcess(self, pid):
        """SIGTERM a process the user owns (UI asks for confirmation first)."""
        try:
            p = psutil.Process(int(pid))
            if p.uids().real != os.getuid() and os.getuid() != 0:
                return "Permission denied: process belongs to another user"
            if int(pid) in (1, os.getpid()):
                return "Refusing to terminate this process"
            os.kill(int(pid), signal.SIGTERM)
            return ""
        except psutil.NoSuchProcess:
            return "Process no longer exists"
        except (psutil.AccessDenied, PermissionError):
            return "Permission denied"
