"""QML application bootstrap."""

import os
import sys
import time
import logging
from pathlib import Path

from PyQt6.QtCore import QUrl, QTimer
from PyQt6.QtGui import QFontDatabase
from PyQt6.QtQml import QQmlApplicationEngine

QML_DIR = Path(__file__).resolve().parent / "qml"
FONTS = Path(__file__).resolve().parent / "resources" / "fonts"
logger = logging.getLogger(__name__)


def load_fonts() -> str:
    """Register Inter + Material Icons. Returns the UI family name."""
    family = "Inter"
    for name in ("InterVariable.ttf", "Inter.ttf"):
        if (FONTS / name).exists():
            fid = QFontDatabase.addApplicationFont(str(FONTS / name))
            fams = QFontDatabase.applicationFontFamilies(fid) if fid != -1 else []
            if fams:
                family = fams[0]
                break
    QFontDatabase.addApplicationFont(str(FONTS / "MaterialIcons-Regular.ttf"))
    return family


def create_engine(controller, family: str):
    engine = QQmlApplicationEngine()
    engine.warnings_log = []
    engine.warnings.connect(lambda ws: engine.warnings_log.extend(w.toString() for w in ws))
    from mambo.branding import LogoProvider
    engine.addImageProvider("logo", LogoProvider())
    ctx = engine.rootContext()
    ctx.setContextProperty("app", controller)
    ctx.setContextProperty("uiFont", family)
    engine.load(QUrl.fromLocalFile(str(QML_DIR / "Main.qml")))
    return engine


SINGLE_NAME = "mambo-single-instance"


def run(argv: list[str]) -> int:
    from PyQt6.QtCore import QCoreApplication, QEvent, Qt
    from PyQt6.QtNetwork import QLocalServer, QLocalSocket
    from PyQt6.QtQuick import QQuickWindow, QSGRendererInterface
    from PyQt6.QtWidgets import QApplication, QSystemTrayIcon

    from mambo.config import Config
    from mambo.controller import Controller
    from mambo.core import security
    from mambo.branding import make_icon
    from mambo.core import console
    from mambo.tray import Tray

    security.setup_logging()
    link = next((a for a in argv[1:] if a.startswith("mumble://")), "")

    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(argv)
    app.setApplicationName("Mambo")
    app.setOrganizationName("Mambo")
    app.setQuitOnLastWindowClosed(False)          # the tray keeps us alive; Controller.shutdown() quits

    if os.environ.get("MAMBO_RESTART"):            # restarted by the updater: wait until the old instance is gone
        for _ in range(40):
            probe = QLocalSocket()
            probe.connectToServer(SINGLE_NAME)
            if not probe.waitForConnected(150):
                break
            time.sleep(0.2)

    # one instance: hand the link (or just "show") to the running one
    sock = QLocalSocket()
    sock.connectToServer(SINGLE_NAME)
    if sock.waitForConnected(300):
        sock.write((link or "show").encode())
        sock.waitForBytesWritten(500)
        return 0
    QLocalServer.removeServer(SINGLE_NAME)
    server = QLocalServer()
    server.listen(SINGLE_NAME)

    cfg = Config()
    accent = cfg.get("ui.accent", "#ff3b4e")
    app.setWindowIcon(make_icon(accent))
    console.apply(bool(cfg.get("ui.show_console", False)))
    if not cfg.get("ui.gpu", True):
        QQuickWindow.setGraphicsApi(QSGRendererInterface.GraphicsApi.Software)

    family = load_fonts()
    ctrl = Controller(cfg)
    if QSystemTrayIcon.isSystemTrayAvailable():
        tray = Tray(ctrl.t, accent)
        tray.show_requested.connect(ctrl.showRequested)
        tray.mute_requested.connect(ctrl.toggleMute)
        tray.deafen_requested.connect(ctrl.toggleDeafen)
        tray.quit_requested.connect(ctrl.shutdown)
        ctrl.tray = tray
        ctrl.trayAvailable = True
        tray.show()
    ctrl.quitRequested.connect(app.quit)

    def restart():
        from mambo.core import updater
        server.close()                               # free the single-instance name for the new process
        updater.relaunch(wait=False)
        ctrl.shutdown()
    ctrl.restartRequested.connect(restart)

    def on_instance():
        conn = server.nextPendingConnection()
        if conn and conn.waitForReadyRead(500):
            msg = bytes(conn.readAll()).decode(errors="ignore")
            if msg.startswith("mumble://"):
                ctrl.quickConnect(msg, "")
        ctrl.showRequested.emit()
    server.newConnection.connect(on_instance)

    engine = create_engine(ctrl, family)
    if not engine.rootObjects():
        logger.error("QML failed to load: %s", engine.warnings_log)
        return 1
    if link:
        QTimer.singleShot(600, lambda: ctrl.quickConnect(link, ""))
    code = app.exec()
    engine.deleteLater()                          # destroy QML before the controller it points to
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    return code
