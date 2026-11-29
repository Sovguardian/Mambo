"""Debug dock — logs and stats."""

from PyQt6.QtWidgets import (
    QDockWidget, QWidget, QVBoxLayout, QTextEdit,
    QHBoxLayout, QPushButton, QLabel
)
from PyQt6.QtCore import Qt
from datetime import datetime


class DebugDock(QDockWidget):
    def __init__(self, parent=None):
        super().__init__("Debug", parent)
        self.setObjectName("DebugDock")
        self.setAllowedAreas(
            Qt.DockWidgetArea.BottomDockWidgetArea |
            Qt.DockWidgetArea.RightDockWidgetArea
        )
        self.setFeatures(
            QDockWidget.DockWidgetFeature.DockWidgetClosable |
            QDockWidget.DockWidgetFeature.DockWidgetMovable |
            QDockWidget.DockWidgetFeature.DockWidgetFloatable
        )

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(4)

        bar = QHBoxLayout()
        clear_btn = QPushButton("Очистить")
        clear_btn.clicked.connect(self.clear)
        bar.addWidget(clear_btn)

        self.stats = QLabel("RTT: —  |  Loss: —  |  Bitrate: —")
        self.stats.setStyleSheet("color: #888; font-size: 12px;")
        bar.addWidget(self.stats)
        bar.addStretch()
        layout.addLayout(bar)

        self.log_view = QTextEdit()
        self.log_view.setObjectName("DebugLog")
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumHeight(180)
        layout.addWidget(self.log_view)

        self.setWidget(content)
        self.log("Debug dock готов.")

    def log(self, message: str, level: str = "INFO"):
        ts = datetime.now().strftime("%H:%M:%S")
        color = {
            "INFO": "#c8c8c8",
            "WARN": "#ffc14a",
            "ERROR": "#ff4655",
            "OK": "#46ff9a",
        }.get(level, "#c8c8c8")
        self.log_view.append(
            f'<span style="color:#666;">[{ts}]</span> '
            f'<span style="color:{color};">{message}</span>'
        )

    def clear(self):
        self.log_view.clear()

    def set_stats(self, rtt=None, loss=None, bitrate=None):
        parts = []
        parts.append(f"RTT: {rtt:.0f} ms" if rtt is not None else "RTT: —")
        parts.append(f"Loss: {loss:.1f}%" if loss is not None else "Loss: —")
        parts.append(f"Bitrate: {bitrate:.0f} kbps" if bitrate is not None else "Bitrate: —")
        self.stats.setText("  |  ".join(parts))
