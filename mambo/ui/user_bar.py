"""Bottom user bar (full window width): who I am, mic level, mute/deafen/settings."""

from PyQt6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QLabel, QFrame, QProgressBar
from PyQt6.QtCore import Qt, pyqtSignal

from mambo.ui.avatar import avatar
from mambo.ui.icons import (
    make_icon_button, set_icon,
    MIC, MIC_OFF, HEADSET, HEADSET_OFF, SETTINGS, BUG, LOGOUT,
)


class UserBar(QWidget):
    mute_toggled = pyqtSignal(bool)
    deafen_toggled = pyqtSignal(bool)
    settings_requested = pyqtSignal()
    debug_toggled = pyqtSignal(bool)
    disconnect_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("UserBar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFixedHeight(56)
        self._muted = False
        self._deafened = False
        self._debug_visible = False
        self._build()

    def _build(self):
        row = QHBoxLayout(self)
        row.setContentsMargins(14, 0, 14, 0)
        row.setSpacing(10)

        self.avatar = QLabel()
        self.avatar.setFixedSize(34, 34)
        row.addWidget(self.avatar)

        names = QVBoxLayout()
        names.setSpacing(0)
        self.user_label = QLabel("Не подключено")
        self.user_label.setObjectName("UserName")
        self.sub_label = QLabel("")
        self.sub_label.setObjectName("MutedLabel")
        names.addStretch()
        names.addWidget(self.user_label)
        names.addWidget(self.sub_label)
        names.addStretch()
        row.addLayout(names)
        row.addStretch()

        self.meter = QProgressBar()
        self.meter.setObjectName("Meter")
        self.meter.setRange(0, 100)
        self.meter.setTextVisible(False)
        self.meter.setFixedSize(90, 6)
        self.meter.setToolTip("Уровень микрофона")
        row.addWidget(self.meter, 0, Qt.AlignmentFlag.AlignVCenter)

        self.mute_btn = make_icon_button(MIC, "Выключить микрофон", checkable=True)
        self.mute_btn.clicked.connect(self._toggle_mute)
        self.deafen_btn = make_icon_button(HEADSET, "Выключить звук", checkable=True)
        self.deafen_btn.clicked.connect(self._toggle_deafen)
        row.addWidget(self.mute_btn)
        row.addWidget(self.deafen_btn)
        row.addWidget(self._sep())
        self.settings_btn = make_icon_button(SETTINGS, "Настройки")
        self.settings_btn.clicked.connect(self.settings_requested.emit)
        self.debug_btn = make_icon_button(BUG, "Панель отладки", checkable=True)
        self.debug_btn.clicked.connect(self._toggle_debug)
        self.disconnect_btn = make_icon_button(LOGOUT, "Отключиться")
        self.disconnect_btn.clicked.connect(self.disconnect_requested.emit)
        row.addWidget(self.settings_btn)
        row.addWidget(self.debug_btn)
        row.addWidget(self.disconnect_btn)
        self.set_user("", connected=False)

    @staticmethod
    def _sep() -> QFrame:
        sep = QFrame()
        sep.setObjectName("VSep")
        sep.setFixedSize(1, 24)
        return sep

    def set_muted(self, muted: bool):
        self._muted = muted
        self.mute_btn.setChecked(muted)
        set_icon(self.mute_btn, MIC_OFF if muted else MIC)

    def set_deafened(self, deafened: bool):
        self._deafened = deafened
        self.deafen_btn.setChecked(deafened)
        set_icon(self.deafen_btn, HEADSET_OFF if deafened else HEADSET)

    def _toggle_mute(self):
        self.set_muted(not self._muted)
        self.mute_toggled.emit(self._muted)

    def _toggle_deafen(self):
        self.set_deafened(not self._deafened)
        self.deafen_toggled.emit(self._deafened)

    toggle_mute = _toggle_mute
    toggle_deafen = _toggle_deafen

    def _toggle_debug(self):
        self._debug_visible = not self._debug_visible
        self.debug_btn.setChecked(self._debug_visible)
        self.debug_toggled.emit(self._debug_visible)

    def set_user(self, name: str, connected: bool = True, server: str = ""):
        self.user_label.setText(name if connected else "Не подключено")
        self.sub_label.setText(server if connected else "Выбери сервер слева")
        self.avatar.setPixmap(avatar(name if connected else "?", 34).pixmap(34, 34))
        self.disconnect_btn.setEnabled(connected)
