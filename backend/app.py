"""NYXOR command-center entry point.

    python -m backend.app [--simulate] [--windowed] [--size 1366x768]
                          [--no-boot] [--lock] [--screenshots DIR]
"""
from __future__ import annotations

import argparse
import logging
import os
import signal
import sys
from pathlib import Path

from PySide6.QtCore import QTimer, QUrl, QMetaObject, Q_ARG, Qt
from PySide6.QtGui import QFontDatabase, QGuiApplication, QIcon
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickImageProvider
from PySide6.QtQuickControls2 import QQuickStyle

from .core import paths
from .core.config import Config
from .core.database import Database
from .core.logging_setup import setup_logging
from .services.app_bridge import AppBridge, VERSION
from .services.monitor_bridge import MonitorBridge
from .services.terminal_bridge import TerminalBridge
from .services.domain_bridges import (AIBridge, AnalysisBridge, AppsBridge, BlueTeamBridge, FilesBridge, ForensicsBridge, NetworkBridge,
                                      PentestBridge, SecurityBridge)

log = logging.getLogger("nyxor")

SCREENS = ["desktop", "terminal", "files", "network", "security", "pentest", "analysis", "forensics",
           "monitor", "assistant", "apps", "settings"]


def parse_args(argv=None):
    p = argparse.ArgumentParser(prog="nyxor", description="NYXOR command center")
    p.add_argument("--simulate", action="store_true", help="use clearly-labelled synthetic metrics")
    p.add_argument("--windowed", action="store_true", help="run in a window instead of fullscreen")
    p.add_argument("--size", default="", help="window size WxH, e.g. 1366x768")
    p.add_argument("--no-boot", action="store_true", help="skip the boot sequence")
    p.add_argument("--lock", action="store_true", help="start on the PAM lock screen")
    p.add_argument("--screenshots", default="", help="render every screen to DIR and exit")
    p.add_argument("--screen", default="", help="initial screen")
    p.add_argument("--verbose", action="store_true")
    return p.parse_args(argv)


class AppIconProvider(QQuickImageProvider):
    """image://appicon/<name-or-absolute-path> -> themed application icon."""

    def __init__(self):
        super().__init__(QQuickImageProvider.ImageType.Pixmap)

    def requestPixmap(self, icon_id, size, requested):  # noqa: N802 - Qt API
        from urllib.parse import unquote
        from PySide6.QtGui import QPixmap
        name = unquote(icon_id)
        side = max(requested.width(), requested.height(), 64)
        icon = QIcon(name) if name.startswith("/") else QIcon.fromTheme(name)
        pm = icon.pixmap(side, side) if not icon.isNull() else QPixmap()
        if pm.isNull():
            pm = QPixmap(1, 1)
            pm.fill(Qt.GlobalColor.transparent)
        if size is not None:
            size.setWidth(pm.width()); size.setHeight(pm.height())
        return pm


def load_fonts() -> list[str]:
    families = []
    for f in sorted((paths.ASSETS_DIR / "fonts").glob("*.ttf")):
        fid = QFontDatabase.addApplicationFont(str(f))
        if fid >= 0:
            families += QFontDatabase.applicationFontFamilies(fid)
    return sorted(set(families))


def main(argv=None) -> int:
    args = parse_args(argv)
    setup_logging(args.verbose)
    paths.ensure_dirs()
    config = Config()
    simulation = args.simulate or os.environ.get("NYXOR_SIMULATION") == "1" \
        or config.get("mode.data_source") == "simulation"

    QQuickStyle.setStyle("Basic")
    if os.environ.get("NYXOR_SOFTWARE_RENDER") == "1":
        os.environ.setdefault("QT_QUICK_BACKEND", "software")
    app = QGuiApplication(sys.argv[:1])
    app.setApplicationName("NYXOR")
    app.setOrganizationName("nyxor")
    app.setApplicationVersion(VERSION)
    icon = paths.BRANDING_DIR / "logos" / "nyxor-icon.svg"
    if icon.exists():
        app.setWindowIcon(QIcon(str(icon)))
    fams = load_fonts()
    log.info("Loaded fonts: %s", ", ".join(fams) or "none")

    db = Database()
    db.add_event("info", "system", f"NYXOR {VERSION} started ({'simulation' if simulation else 'live'} mode)")

    bridges = {}
    bridges["App"] = AppBridge(config, db, simulation)
    bridges["Monitor"] = MonitorBridge(config, simulation)
    bridges["Terminal"] = TerminalBridge(config)
    bridges["Network"] = NetworkBridge(db)
    bridges["Security"] = SecurityBridge(db)
    bridges["Pentest"] = PentestBridge(db, config)
    bridges["BlueTeam"] = BlueTeamBridge(db)
    bridges["Analysis"] = AnalysisBridge(db, config)
    bridges["Forensics"] = ForensicsBridge(db)
    bridges["Files"] = FilesBridge()
    bridges["Apps"] = AppsBridge(db, config)
    bridges["AI"] = AIBridge(config, db, bridges["Monitor"])

    engine = QQmlApplicationEngine()
    engine.addImageProvider("appicon", AppIconProvider())
    ctx = engine.rootContext()
    for name, obj in bridges.items():
        ctx.setContextProperty(name, obj)
    w, h = 1920, 1080
    if args.size and "x" in args.size:
        try:
            w, h = (int(v) for v in args.size.lower().split("x", 1))
        except ValueError:
            pass
    ctx.setContextProperty("LaunchOptions", {
        "windowed": bool(args.windowed or args.screenshots or not config.get("startup.fullscreen", True)),
        "width": w, "height": h,
        "boot": not (args.no_boot or args.screenshots) and bool(config.get("startup.show_boot_sequence", True)),
        "lock": bool(args.lock or config.get("startup.require_unlock", False)),
        "screen": args.screen or config.get("startup.default_screen", "desktop"),
        "screenshotMode": bool(args.screenshots),
    })
    errors: list[str] = []
    engine.warnings.connect(lambda ws: errors.extend(w.toString() for w in ws))
    engine.load(QUrl.fromLocalFile(str(paths.QML_DIR / "main.qml")))
    if not engine.rootObjects():
        log.error("Failed to load QML:\n%s", "\n".join(errors))
        return 1
    root = engine.rootObjects()[0]

    signal.signal(signal.SIGINT, lambda *_: app.quit())
    signal.signal(signal.SIGTERM, lambda *_: app.quit())
    tick = QTimer()
    tick.start(250)
    tick.timeout.connect(lambda: None)  # let Python handle signals

    if args.screenshots:
        out = Path(args.screenshots)
        out.mkdir(parents=True, exist_ok=True)
        queue = list(SCREENS) + ["__boot", "__lock"]

        def shoot_next():
            if not queue:
                app.quit()
                return
            name = queue.pop(0)
            QMetaObject.invokeMethod(root, "showScreen", Qt.ConnectionType.DirectConnection,
                                     Q_ARG("QVariant", name))
            QTimer.singleShot(700 if name == "__boot" else 1800, lambda: grab(name))

        def grab(name):
            img = root.grabWindow()
            fn = out / f"{w}x{h}-{name.strip('_')}.png"
            img.save(str(fn))
            log.info("screenshot %s", fn)
            shoot_next()

        QTimer.singleShot(2500, shoot_next)

    rc = app.exec()
    # Destroy the QML scene while the context properties still exist, so no
    # binding is re-evaluated against a deleted bridge during shutdown.
    log.info("event loop finished; tearing down QML")
    # Bindings re-evaluated while the scene is being destroyed can report
    # spurious "of null" TypeErrors; they are shutdown noise, not runtime errors.
    from PySide6.QtCore import qInstallMessageHandler
    qInstallMessageHandler(lambda *_a: None)
    root.deleteLater()
    app.processEvents()
    bridges["Terminal"].shutdown()
    bridges["AI"].shutdown()
    from .ai.llm import LocalLLM
    LocalLLM.instance().stop()
    db.add_event("info", "system", "NYXOR shut down")
    if errors:
        log.warning("QML warnings during run:\n%s", "\n".join(errors[:50]))
    db.close()
    return rc


if __name__ == "__main__":
    sys.exit(main())
