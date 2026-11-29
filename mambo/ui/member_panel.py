"""Right panel: people in my current channel."""

from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QListWidget, QListWidgetItem
from PyQt6.QtCore import Qt, QSize, pyqtSignal

from mambo.ui.avatar import avatar
from mambo.ui.channel_panel import user_text, TALK_COLOR, NORMAL_COLOR


class MemberPanel(QWidget):
    user_menu = pyqtSignal(int, object)  # session, global QPoint

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("MemberPanel")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFixedWidth(240)
        self._items: dict[int, tuple[QListWidgetItem, str]] = {}
        self._build()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.header = QLabel("В КАНАЛЕ — 0")
        self.header.setObjectName("MemberHeader")
        layout.addWidget(self.header)

        self.list = QListWidget()
        self.list.setFrameShape(QListWidget.Shape.NoFrame)
        self.list.setIconSize(QSize(28, 28))
        self.list.setStyleSheet("""
            QListWidget { background: transparent; outline: none; padding: 8px 6px; }
            QListWidget::item { padding: 6px 8px; border-radius: 6px; }
            QListWidget::item:hover { background-color: #2a2a2a; }
            QListWidget::item:selected { background-color: transparent; }
        """)
        layout.addWidget(self.list)
        self.list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.list.customContextMenuRequested.connect(self._on_menu)
        self._set_placeholder()

    def _on_menu(self, pos):
        item = self.list.itemAt(pos)
        session = item.data(Qt.ItemDataRole.UserRole) if item else None
        if session is not None:
            self.user_menu.emit(session, self.list.viewport().mapToGlobal(pos))

    def _set_placeholder(self):
        self.list.clear()
        self._items.clear()
        item = QListWidgetItem("Нет подключения")
        item.setFlags(Qt.ItemFlag.NoItemFlags)
        item.setForeground(NORMAL_COLOR)
        self.list.addItem(item)
        self.header.setText("В КАНАЛЕ — 0")

    def set_users(self, users: list[dict], talking: set = frozenset()):
        """users: only those in my channel."""
        self.list.clear()
        self._items.clear()
        self.header.setText(f"В КАНАЛЕ — {len(users)}")
        for u in sorted(users, key=lambda u: u["name"].lower()):
            item = QListWidgetItem(user_text(u))
            item.setData(Qt.ItemDataRole.UserRole, u["session"])
            self.list.addItem(item)
            self._items[u["session"]] = (item, u["name"])
            self._style(u["session"], u["session"] in talking)

    def _style(self, session: int, talking: bool):
        item, name = self._items[session]
        item.setIcon(avatar(name, 28, talking))
        item.setForeground(TALK_COLOR if talking else NORMAL_COLOR)

    def set_talking(self, session: int, talking: bool):
        if session in self._items:
            self._style(session, talking)
