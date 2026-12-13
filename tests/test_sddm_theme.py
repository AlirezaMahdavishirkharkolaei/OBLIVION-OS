"""Load the SDDM greeter theme with a mock `sddm` API and check login wiring."""
import os
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import Property, QObject, QUrl, Qt, Signal, Slot  # noqa: E402
from PySide6.QtGui import QGuiApplication, QStandardItem, QStandardItemModel  # noqa: E402
from PySide6.QtQuick import QQuickView  # noqa: E402

THEME = Path(__file__).resolve().parents[1] / "branding" / "sddm" / "oblivion"


class MockSddm(QObject):
    loginFailed = Signal()
    loginSucceeded = Signal()

    def __init__(self):
        super().__init__()
        self.calls = []

    @Slot(str, str, int)
    def login(self, user, password, session):
        self.calls.append((user, password, session))
        self.loginFailed.emit()

    @Slot()
    def powerOff(self): pass

    @Slot()
    def reboot(self): pass

    @Slot()
    def suspend(self): pass

    canPowerOff = Property(bool, lambda self: True, constant=True)
    canReboot = Property(bool, lambda self: True, constant=True)
    canSuspend = Property(bool, lambda self: False, constant=True)
    hostName = Property(str, lambda self: "oblivion-live", constant=True)


class Sessions(QStandardItemModel):
    NameRole = Qt.ItemDataRole.UserRole + 4

    def roleNames(self):
        return {self.NameRole: b"name"}

    lastIndex = Property(int, lambda self: 0, constant=True)


class Users(QObject):
    lastUser = Property(str, lambda self: "user", constant=True)


def test_sddm_theme_loads_and_calls_login(tmp_path):
    app = QGuiApplication.instance() or QGuiApplication(["t"])
    view = QQuickView()
    sddm, users, sessions = MockSddm(), Users(), Sessions()
    for name in ("OBLIVION Command Center", "Plasma (X11)"):
        it = QStandardItem(); it.setData(name, Sessions.NameRole); sessions.appendRow(it)
    ctx = view.rootContext()
    ctx.setContextProperty("sddm", sddm)
    ctx.setContextProperty("userModel", users)
    ctx.setContextProperty("sessionModel", sessions)
    ctx.setContextProperty("config", {"background": "background.jpg"})
    errors = []
    view.engine().warnings.connect(lambda ws: errors.extend(w.toString() for w in ws))
    view.setSource(QUrl.fromLocalFile(str(THEME / "Main.qml")))
    assert view.status() == QQuickView.Status.Ready, errors
    root = view.rootObject()
    view.resize(1920, 1080); view.show()
    app.processEvents()
    root.findChild(QObject, "") if False else None
    # simulate a login attempt through the theme's function
    from PySide6.QtCore import QMetaObject
    QMetaObject.invokeMethod(root, "doLogin")
    app.processEvents()
    assert sddm.calls and sddm.calls[0][0] == "user"
    assert "Login failed" in root.property("errorText")
    img = view.grabWindow()
    out = os.environ.get("OBLIVION_SHOT_DIR")
    if out:
        img.save(str(Path(out) / "sddm-greeter.png"))
    assert not [e for e in errors if "Error" in e or "TypeError" in e], errors
