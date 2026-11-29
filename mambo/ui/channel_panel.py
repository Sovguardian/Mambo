"""Channel tree with the users sitting in each channel."""

from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QTreeWidget, QTreeWidgetItem
from PyQt6.QtGui import QBrush, QColor
from PyQt6.QtCore import Qt, QSize, pyqtSignal

from mambo.ui.avatar import avatar

ID_ROLE = Qt.ItemDataRole.UserRole
SESSION_ROLE = Qt.ItemDataRole.UserRole + 1
TALK_COLOR = QBrush(QColor("#46ff9a"))
NORMAL_COLOR = QBrush(QColor("#d8d8d8"))


def user_text(u: dict) -> str:
    flags = (" 🔇" if u.get("muted") else "") + (" 🎧✕" if u.get("deafened") else "")
    return u["name"] + flags


class ChannelPanel(QWidget):
    channel_selected = pyqtSignal(int)      # channel id
    user_menu = pyqtSignal(int, object)     # session, global QPoint
    channel_menu = pyqtSignal(int, object)  # channel id, global QPoint

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("ChannelPanel")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFixedWidth(240)
        self._user_items: dict[int, tuple[QTreeWidgetItem, str]] = {}
        self._build()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QLabel("КАНАЛЫ")
        header.setObjectName("ChannelHeader")
        layout.addWidget(header)

        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setIndentation(16)
        self.tree.setIconSize(QSize(22, 22))
        self.tree.setFrameShape(QTreeWidget.Shape.NoFrame)
        self.tree.setStyleSheet("""
            QTreeWidget { background: transparent; outline: none; padding: 8px 6px; }
            QTreeWidget::item { padding: 5px 6px; border-radius: 6px; }
            QTreeWidget::item:hover { background-color: #2a2a2a; }
            QTreeWidget::item:selected { background-color: #323232; color: #ff4655; }
        """)
        layout.addWidget(self.tree)
        self.tree.itemClicked.connect(self._on_item)
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._on_menu)

    def _on_item(self, item, _column):
        cid = item.data(0, ID_ROLE)
        if cid is not None:
            self.channel_selected.emit(cid)

    def _on_menu(self, pos):
        item = self.tree.itemAt(pos)
        if not item:
            return
        gp = self.tree.viewport().mapToGlobal(pos)
        session = item.data(0, SESSION_ROLE)
        if session is not None:
            self.user_menu.emit(session, gp)
        elif item.data(0, ID_ROLE) is not None:
            self.channel_menu.emit(item.data(0, ID_ROLE), gp)

    def clear(self):
        self.tree.clear()
        self._user_items.clear()

    def set_state(self, channels: list[dict], users: list[dict], talking: set, my_channel_id=None):
        """Rebuild the whole tree: channels (parent -1 = root) with their users."""
        self.clear()
        by_id = {c["id"]: c for c in channels}
        children: dict[int, list] = {}
        for c in channels:
            parent = c["parent"] if c["parent"] in by_id else -1
            children.setdefault(parent, []).append(c)

        def add(parent_widget, ch):
            item = QTreeWidgetItem(parent_widget, [ch["name"] or "Root"])
            item.setData(0, ID_ROLE, ch["id"])
            f = item.font(0)
            f.setBold(ch["id"] == my_channel_id)
            item.setFont(0, f)
            if ch["id"] == my_channel_id:
                item.setForeground(0, QBrush(QColor("#ff4655")))
            for u in sorted((u for u in users if u["channel_id"] == ch["id"]), key=lambda u: u["name"].lower()):
                ui = QTreeWidgetItem(item, [user_text(u)])
                ui.setData(0, SESSION_ROLE, u["session"])
                self._user_items[u["session"]] = (ui, u["name"])
                self._style_user(u["session"], u["session"] in talking)
            for sub in sorted(children.get(ch["id"], []), key=lambda c: (c.get("position", 0), c["name"])):
                add(item, sub)

        for root in sorted(children.get(-1, []), key=lambda c: (c.get("position", 0), c["name"])):
            add(self.tree, root)
        self.tree.expandAll()

    def _style_user(self, session: int, talking: bool):
        item, name = self._user_items[session]
        item.setIcon(0, avatar(name, 22, talking))
        item.setForeground(0, TALK_COLOR if talking else NORMAL_COLOR)

    def set_talking(self, session: int, talking: bool):
        if session in self._user_items:
            self._style_user(session, talking)
