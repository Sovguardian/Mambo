"""Small list model for QML: rows are plain dicts, roles are fixed up front."""

from PyQt6.QtCore import QAbstractListModel, QModelIndex, Qt, pyqtProperty, pyqtSignal, pyqtSlot


class DictModel(QAbstractListModel):
    countChanged = pyqtSignal()

    def __init__(self, roles: list[str], parent=None):
        super().__init__(parent)
        self._roles = roles
        self._rows: list[dict] = []

    def roleNames(self):
        return {Qt.ItemDataRole.UserRole + 1 + i: r.encode() for i, r in enumerate(self._roles)}

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._rows)

    def data(self, index, role):
        if not index.isValid():
            return None
        return self._rows[index.row()].get(self._roles[role - Qt.ItemDataRole.UserRole - 1])

    @pyqtProperty(int, notify=countChanged)
    def count(self):
        return len(self._rows)

    def set_rows(self, rows: list[dict]):
        self.beginResetModel()
        self._rows = list(rows)
        self.endResetModel()
        self.countChanged.emit()

    def append(self, row: dict):
        n = len(self._rows)
        self.beginInsertRows(QModelIndex(), n, n)
        self._rows.append(row)
        self.endInsertRows()
        self.countChanged.emit()

    def update(self, i: int, patch: dict):
        if 0 <= i < len(self._rows):
            self._rows[i].update(patch)
            ix = self.index(i)
            roles = [Qt.ItemDataRole.UserRole + 1 + self._roles.index(k) for k in patch if k in self._roles]
            self.dataChanged.emit(ix, ix, roles)

    def find(self, key: str, value) -> int:
        for i, r in enumerate(self._rows):
            if r.get(key) == value:
                return i
        return -1

    def rows(self) -> list[dict]:
        return self._rows

    def trim(self, keep: int):
        extra = len(self._rows) - keep
        if extra > 0:
            self.beginRemoveRows(QModelIndex(), 0, extra - 1)
            del self._rows[:extra]
            self.endRemoveRows()
            self.countChanged.emit()

    @pyqtSlot()
    def clear(self):
        self.set_rows([])
