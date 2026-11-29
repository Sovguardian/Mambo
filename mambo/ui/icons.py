"""Material Icons (Google Fonts) helpers for Mambo."""

from pathlib import Path
from PyQt6.QtGui import QFont, QFontDatabase
from PyQt6.QtWidgets import QPushButton, QLabel

_ICON_FAMILY: str | None = None
_LOADED = False

# Ligature names from Material Icons
# https://fonts.google.com/icons
MIC = "mic"
MIC_OFF = "mic_off"
HEADSET = "headset"
HEADSET_OFF = "headset_off"
SETTINGS = "settings"
BUG = "bug_report"
LOGOUT = "logout"
LOGIN = "login"
DNS = "dns"
HUB = "hub"
TAG = "tag"
TAG = "tag"
VOLUME = "volume_up"
CHAT = "chat"
PERSON = "person"
GROUP = "group"
ADD = "add"
LINK = "link"
POWER = "power_settings_new"
WIFI = "wifi"
WIFI_OFF = "wifi_off"
STORAGE = "storage"
PUBLIC = "public"
STAR = "star"
STAR_BORDER = "star_border"


def load_icon_font() -> str:
    """Load Material Icons TTF. Returns family name."""
    global _ICON_FAMILY, _LOADED
    if _LOADED and _ICON_FAMILY:
        return _ICON_FAMILY

    fonts_dir = Path(__file__).resolve().parents[1] / "resources" / "fonts"
    path = fonts_dir / "MaterialIcons-Regular.ttf"
    family = "Material Icons"

    if path.exists():
        fid = QFontDatabase.addApplicationFont(str(path))
        if fid != -1:
            families = QFontDatabase.applicationFontFamilies(fid)
            if families:
                family = families[0]

    _ICON_FAMILY = family
    _LOADED = True
    return family


def icon_font(size: int = 20) -> QFont:
    family = load_icon_font()
    font = QFont(family, size)
    font.setStyleStrategy(QFont.StyleStrategy.PreferQuality)
    return font


def make_icon_button(
    ligature: str,
    tooltip: str = "",
    *,
    checkable: bool = False,
    size: int = 36,
    icon_size: int = 20,
) -> QPushButton:
    """QPushButton that shows a Material Icon glyph."""
    load_icon_font()
    btn = QPushButton(ligature)
    btn.setFont(icon_font(icon_size))
    btn.setToolTip(tooltip)
    btn.setCheckable(checkable)
    btn.setFixedSize(size, size)
    btn.setCursor(btn.cursor())
    from PyQt6.QtCore import Qt
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    btn.setStyleSheet(
        f"""
        QPushButton {{
            font-family: "{load_icon_font()}";
            font-size: {icon_size}px;
            background: transparent;
            border: none;
            border-radius: 6px;
            color: #a8a8a8;
            padding: 0;
        }}
        QPushButton:hover {{
            background-color: #2a2a2a;
            color: #f2f2f2;
        }}
        QPushButton:checked {{
            background-color: #b83540;
            color: #ff4655;
        }}
        """
    )
    return btn


def set_icon(btn: QPushButton, ligature: str, icon_size: int = 20):
    btn.setFont(icon_font(icon_size))
    btn.setText(ligature)
