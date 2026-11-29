"""System tray icon (generated, no asset files)."""

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap
from PyQt6.QtWidgets import QMenu, QSystemTrayIcon


def make_icon(accent: str = "#ff3b4e") -> QIcon:
    pm = QPixmap(64, 64)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(QColor(accent))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawRoundedRect(2, 2, 60, 60, 14, 14)
    p.setPen(QColor("white"))
    f = QFont()
    f.setPixelSize(40)
    f.setBold(True)
    p.setFont(f)
    p.drawText(pm.rect(), Qt.AlignmentFlag.AlignCenter, "M")
    p.end()
    return QIcon(pm)


class Tray(QSystemTrayIcon):
    show_requested = pyqtSignal()
    mute_requested = pyqtSignal()
    deafen_requested = pyqtSignal()
    quit_requested = pyqtSignal()

    def __init__(self, t, parent=None):
        """t: translate function (key -> text)."""
        super().__init__(make_icon(), parent)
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
