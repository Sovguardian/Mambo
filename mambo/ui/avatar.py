"""Round initial-letter avatars (cached)."""

from functools import lru_cache

from PyQt6.QtGui import QIcon, QPixmap, QPainter, QColor, QFont, QPen
from PyQt6.QtCore import Qt

HUES = [350, 24, 45, 150, 175, 205, 260, 300]


@lru_cache(maxsize=512)
def avatar(name: str, size: int = 28, talking: bool = False) -> QIcon:
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    hue = HUES[sum(map(ord, name)) % len(HUES)]
    p.setBrush(QColor.fromHsl(hue, 120, 90))
    p.setPen(Qt.PenStyle.NoPen)
    ring = 2 if talking else 0
    p.drawEllipse(ring, ring, size - 2 * ring, size - 2 * ring)
    if talking:
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor("#46ff9a"), 2))
        p.drawEllipse(1, 1, size - 2, size - 2)
    p.setPen(QColor("white"))
    f = QFont()
    f.setPixelSize(int(size * 0.5))
    f.setBold(True)
    p.setFont(f)
    p.drawText(pm.rect(), Qt.AlignmentFlag.AlignCenter, (name[:1] or "?").upper())
    p.end()
    return QIcon(pm)
