"""System tray icon."""

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QMenu, QSystemTrayIcon

from mambo.branding import make_icon


class Tray(QSystemTrayIcon):
    show_requested = pyqtSignal()
    mute_requested = pyqtSignal()
    deafen_requested = pyqtSignal()
    quit_requested = pyqtSignal()

    def __init__(self, t, accent="#ff3b4e", parent=None):
        """t: translate function (key -> text)."""
        super().__init__(make_icon(accent), parent)
        self.setToolTip("Mambo")
        menu = QMenu()
        menu.addAction("Mambo", self.show_requested.emit)
        self.mute_act = menu.addAction(t("user.mute"), self.mute_requested.emit)
        self.mute_act.setCheckable(True)
        self.deafen_act = menu.addAction(t("user.deafen"), self.deafen_requested.emit)
        self.deafen_act.setCheckable(True)
        menu.addSeparator()
        menu.addAction(t("common.close"), self.quit_requested.emit)
        self._menu = menu
        self.setContextMenu(menu)
        self.activated.connect(lambda r: self.show_requested.emit() if r in (
            QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick) else None)

    def set_state(self, muted: bool, deafened: bool):
        self.mute_act.setChecked(muted)
        self.deafen_act.setChecked(deafened)
