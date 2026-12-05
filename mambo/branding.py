"""The logo: one white-on-transparent PNG, painted in the accent colour at run time (UI, tray, window icon)."""

from pathlib import Path

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QColor, QIcon, QImage, QPainter, QPixmap
from PyQt6.QtQuick import QQuickImageProvider

LOGO = Path(__file__).resolve().parent / "resources" / "logo.png"


def tinted(color: str, height: int = 0) -> QImage:
    img = QImage(str(LOGO))
    if img.isNull():
        return img
    if height > 0 and height != img.height():
        img = img.scaledToHeight(height, Qt.TransformationMode.SmoothTransformation)
    img = img.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
    p = QPainter(img)
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
    p.fillRect(img.rect(), QColor(color))
    p.end()
    return img


def make_icon(accent: str = "#ff3b4e") -> QIcon:
    """Square icon (tray / window): the logo centred on a transparent canvas."""
    logo = tinted(accent)
    size = 256
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    if not logo.isNull():
        logo = logo.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        p = QPainter(pm)
        p.drawImage((size - logo.width()) // 2, (size - logo.height()) // 2, logo)
        p.end()
    return QIcon(pm)


class LogoProvider(QQuickImageProvider):
    """image://logo/<hex without #> -> the logo in that colour (works on every render backend, unlike shader effects)."""

    def __init__(self):
        super().__init__(QQuickImageProvider.ImageType.Image)

    def requestImage(self, id, requestedSize: QSize):
        img = tinted("#" + id.split("?")[0].lstrip("#"), max(0, requestedSize.height()))
        return img, img.size()
