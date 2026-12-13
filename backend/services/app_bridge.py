"""Core application bridge: config, notifications, boot checks, power, auth."""
from __future__ import annotations

import logging
import os
import time

from PySide6.QtCore import QObject, Property, Signal, Slot, QTimer, QProcess

from .. import __name__ as _pkg  # noqa: F401
from ..auth import pam_auth
from ..core import paths
from ..monitoring import system_monitor as sm
from ..networking import network_info as ni
from ..security import security_status as ss
from ..utils import proc
from .qt_common import jsonable, run_async

log = logging.getLogger("oblivion.app")
VERSION = "0.1.0"


class AppBridge(QObject):
    notify = Signal(str, str, str)               # severity, title, body
    configChanged = Signal()
    bootStep = Signal(int, str, str, str)        # index, name, state, detail
    bootFinished = Signal()
    authResult = Signal(bool, str)
    navigateRequested = Signal(str, "QVariant")  # screen, params
    insertTerminalCommand = Signal(str)

    def __init__(self, config, db, simulation: bool):
        super().__init__()
        self._config, self._db, self._sim = config, db, simulation
        self._auth_busy = False

    # ------------------------------------------------------------- props
    @Property(str, constant=True)
    def version(self):
        return VERSION

    @Property(bool, constant=True)
    def simulation(self):
        return self._sim

    @Property(str, constant=True)
    def userName(self):
        return pam_auth.current_user()

    @Property(str, constant=True)
    def assetsUrl(self):
        return paths.PROJECT_ROOT.as_uri()

    @Property(bool, constant=True)
    def pamAvailable(self):
        return pam_auth.available()

    @Property(str, constant=True)
    def desktopSession(self):
        return os.environ.get("XDG_CURRENT_DESKTOP", "") or "none"

    # ------------------------------------------------------------ config
    @Slot(str, result="QVariant")
    def cfg(self, key):
        return jsonable(self._config.get(key))

    @Slot(str, "QVariant", result=bool)
    def setCfg(self, key, value):
        if hasattr(value, "toVariant"):
            value = value.toVariant()
        if isinstance(value, float) and value.is_integer() and isinstance(self._config.get(key), int):
            value = int(value)
        ok = self._config.set(key, value)
        if ok:
            self.configChanged.emit()
        return ok

    @Slot()
    def resetConfig(self):
        self._config.reset()
        self.configChanged.emit()

    # ------------------------------------------------------ notifications
    @Slot(str, str, str)
    def postNotification(self, severity, title, body):
        self._db.add_event(severity if severity in ("info", "ok", "warning", "critical") else "info", "ui", f"{title}: {body}")
        self.notify.emit(severity, title, body)

    @Slot(str, "QVariant")
    def navigate(self, screen, params):
        self.navigateRequested.emit(screen, params)

    @Slot(str)
    def sendToTerminal(self, command):
        """Insert a command into the active terminal WITHOUT pressing Enter."""
        self.insertTerminalCommand.emit(command.replace("\n", " ").replace("\r", " "))

    # -------------------------------------------------------------- boot
    @Slot()
    def runBootChecks(self):
        steps = [
            ("System initialization", self._step_system),
            ("Hardware detection", self._step_hardware),
            ("Network initialization", self._step_network),
            ("Security baseline", self._step_security),
            ("Desktop environment", self._step_desktop),
        ]

        def run_step(i=0):
            if i >= len(steps):
                self.bootFinished.emit()
                return
            name, fn = steps[i]
            self.bootStep.emit(i, name, "running", "")

            def done(res):
                state, detail = res
                self.bootStep.emit(i, name, state, detail)
                QTimer.singleShot(120, lambda: run_step(i + 1))

            run_async(fn, done, lambda err: done(("warning", f"check failed: {err}")))

        run_step()

    def _step_system(self):
        osr = sm.hardware_info()
        mode = "SIMULATION MODE" if self._sim else "live data"
        live = " (live medium)" if osr["live_session"] else ""
        return "ok", f"{osr['os']}, kernel {osr['kernel']}{live} - {mode}"

    def _step_hardware(self):
        hw = sm.hardware_info()
        from ..files.file_service import human_size
        cpu = hw["cpu_model"] or "CPU"
        gpu = f", {len(hw['gpus'])} GPU" if hw["gpus"] else ", no DRM GPU"
        return "ok", f"{cpu} ({hw['cpu_cores_logical']} threads), {human_size(hw['mem_total'])} RAM{gpu}"

    def _step_network(self):
        st = ni.connection_status()
        if st["connected"]:
            return "ok", f"Online via {', '.join(st['active_interfaces'])}"
        return "warning", "No network connection (offline mode available)"

    def _step_security(self):
        fw = ss.firewall_status()
        mac = ss.mac_check()
        state = "ok" if fw["state"] == "ok" and mac["state"] == "ok" else "warning"
        return state, f"{fw['name']}: {fw['detail']}; {mac['name']}: {mac['detail']}"

    def _step_desktop(self):
        de = os.environ.get("XDG_CURRENT_DESKTOP") or "standalone"
        plat = os.environ.get("QT_QPA_PLATFORM") or os.environ.get("XDG_SESSION_TYPE") or "x11"
        return "ok", f"Session {de} on {plat}"

    # -------------------------------------------------------------- auth
    @Slot(str)
    def authenticate(self, password):
        """PAM authentication of the current user (lock screen)."""
        if self._auth_busy:
            return
        self._auth_busy = True
        user = pam_auth.current_user()
        pw = password

        def work():
            return pam_auth.authenticate(user, pw)

        def done(res):
            self._auth_busy = False
            ok, msg = res
            self._db.add_event("ok" if ok else "warning", "auth", f"Unlock {'succeeded' if ok else 'failed'} for {user}")
            self.authResult.emit(ok, msg)

        run_async(work, done, lambda e: (setattr(self, "_auth_busy", False), self.authResult.emit(False, e)))
        del password, pw

    # ------------------------------------------------------------- power
    @Slot(str, result=str)
    def power(self, action):
        """User-initiated power action via systemd-logind (polkit decides)."""
        cmds = {"poweroff": ["systemctl", "poweroff"], "reboot": ["systemctl", "reboot"],
                "suspend": ["systemctl", "suspend"],
                "logout": ["qdbus", "org.kde.Shutdown", "/Shutdown", "logout"]}
        if action not in cmds:
            return "Unknown action"
        if self._sim:
            return f"Simulation mode: '{action}' not executed"
        argv = cmds[action]
        if not proc.which(argv[0]):
            return f"{argv[0]} not available"
        ok = QProcess.startDetached(argv[0], argv[1:])
        self._db.add_event("info", "power", f"{action} requested")
        return "" if ok else f"Could not start {action}"

    @Slot(result=str)
    def timeString(self):
        return time.strftime("%H:%M:%S")
