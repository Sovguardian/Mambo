"""Theme engine — Valorant-inspired + modern Steam/PS feel. Inter from Google Fonts."""

from pathlib import Path
from PyQt6.QtWidgets import QWidget
from PyQt6.QtGui import QFontDatabase


PALETTE = {
    "bg_deep": "#0c0c0c",
    "bg_main": "#141414",
    "bg_panel": "#181818",
    "bg_elevated": "#222222",
    "bg_hover": "#2a2a2a",
    "bg_active": "#323232",
    "border": "#2a2a2a",
    "border_strong": "#3d3d3d",
    "text_primary": "#f2f2f2",
    "text_secondary": "#a8a8a8",
    "text_muted": "#6b6b6b",
    "accent": "#ff4655",
    "accent_hover": "#ff5c6a",
    "accent_dim": "#b83540",
    "success": "#3dd68c",
    "warning": "#f5a524",
    "danger": "#ff4655",
    "online": "#3ba55d",
    "speaking": "#faa61a",
}


def ensure_fonts_loaded() -> str:
    """Idempotent font load; returns preferred family name."""
    fonts_dir = Path(__file__).resolve().parents[1] / "resources" / "fonts"
    for name in ("InterVariable.ttf", "Inter.ttf", "Inter-Regular.ttf"):
        path = fonts_dir / name
        if path.exists():
            fid = QFontDatabase.addApplicationFont(str(path))
            if fid != -1:
                families = QFontDatabase.applicationFontFamilies(fid)
                if families:
                    return families[0]
    return "Inter"


QSS = r"""
    QMainWindow, QWidget {
        background-color: @bg_deep;
        color: @text_primary;
        font-family: "@family", "Segoe UI", "Helvetica Neue", sans-serif;
        font-size: 13px;
    }
    QToolTip { background-color: @bg_elevated; color: @text_primary; border: 1px solid @border_strong;
               padding: 6px 10px; border-radius: 6px; }
    QMenu { background-color: @bg_elevated; border: 1px solid @border_strong; padding: 6px; border-radius: 8px; }
    QMenu::item { padding: 7px 22px 7px 14px; border-radius: 5px; }
    QMenu::item:selected { background-color: @bg_hover; }
    QMenu::item:disabled { color: @text_muted; }
    QMenu::separator { height: 1px; background: @border; margin: 5px 6px; }

    #Transparent, #HomeBody, #HomePage { background: transparent; }
    #HomeBody, #HomePage { background-color: @bg_main; }

    /* ---------- sidebar ---------- */
    #Sidebar { background-color: @bg_main; border-right: 1px solid @border; }
    #Logo { background-color: @bg_main; min-height: 44px; max-height: 44px; padding: 0 20px; font-size: 15px; font-weight: 700;
            letter-spacing: 0.14em; color: @accent; border-bottom: 1px solid @border; }
    #SectionLabel { background: transparent; color: @text_muted; font-size: 11px; font-weight: 600;
                    letter-spacing: 0.08em; padding: 2px 0; }
    #MutedLabel { background: transparent; color: @text_muted; font-size: 12px; }
    #StatusLabel { background: transparent; color: @text_secondary; font-size: 14px; font-weight: 600; }
    #StatusLabel[on="true"], #MutedLabel[on="true"] { color: @success; }
    #NavButton { background-color: transparent; border: none; border-radius: 8px; text-align: left; }
    #NavButton:hover { background-color: @bg_hover; }
    #NavButton:checked { background-color: @bg_active; }
    #NavIcon, #NavLabel { background: transparent; }
    #NavIcon { color: @text_secondary; font-family: "Material Icons"; font-size: 20px; }
    #NavIcon[on="true"] { color: @accent; }
    #NavLabel { color: @text_primary; font-size: 13px; font-weight: 500; }
    #MiniCard { background-color: @bg_elevated; border: 1px solid @border; border-radius: 10px; }
    #MiniCard QLabel { background: transparent; }

    /* ---------- buttons ---------- */
    QPushButton#Primary, QPushButton#PrimarySmall { background-color: @accent; color: white; border: none;
        border-radius: 8px; font-weight: 600; padding: 10px 18px; }
    QPushButton#Primary:hover, QPushButton#PrimarySmall:hover { background-color: @accent_hover; }
    QPushButton#Secondary, QPushButton#SecondarySmall { background-color: @bg_active; color: @text_primary;
        border: 1px solid @border_strong; border-radius: 8px; font-weight: 500; padding: 10px 16px; }
    QPushButton#Secondary:hover, QPushButton#SecondarySmall:hover { background-color: @border_strong; }
    QPushButton#Secondary:disabled { color: @text_muted; }
    QPushButton#PrimarySmall, QPushButton#SecondarySmall { padding: 6px 10px; font-size: 12px; }
    QPushButton#Link { background: transparent; border: none; color: @accent; padding: 2px 0; font-weight: 500; }
    QPushButton#Link:hover { color: @accent_hover; text-decoration: underline; }

    /* ---------- home ---------- */
    #HomeTitle { background: transparent; font-size: 28px; font-weight: 700; }
    #Card { background-color: @bg_panel; border: 1px solid @border; border-radius: 12px; }
    #Card QLabel { background: transparent; }
    #CardTitle { font-size: 15px; font-weight: 600; }
    #Card QLineEdit { background-color: @bg_elevated; border: 1px solid @border; border-radius: 8px;
                      padding: 10px 12px; color: @text_primary; selection-background-color: @accent; }
    #Card QLineEdit:focus { border-color: @accent; }
    #Row { background-color: @bg_panel; border: 1px solid @border; border-radius: 10px; }
    #Row QLabel { background: transparent; }
    #RowTitle { font-size: 14px; font-weight: 600; }
    #Kbd { background-color: @bg_elevated; border: 1px solid @border_strong; border-radius: 6px;
           padding: 3px 10px; font-weight: 600; color: @text_primary; }

    /* ---------- session view ---------- */
    #ChannelPanel, #MemberPanel { background-color: @bg_panel; }
    #ChannelPanel { border-right: 1px solid @border; }
    #MemberPanel { border-left: 1px solid @border; }
    #ChatPanel { background-color: @bg_main; }
    #ChannelHeader, #ChatHeader, #MemberHeader { background-color: @bg_elevated; border-bottom: 1px solid @border;
        min-height: 44px; max-height: 44px; padding: 0 16px; font-weight: 600; font-size: 11px;
        letter-spacing: 0.08em; color: @text_secondary; }
    #ChatHeader { color: @text_primary; font-size: 14px; letter-spacing: 0; }
    #ChatView { background-color: @bg_main; border: none; padding: 12px 16px; font-size: 13px; }
    #MessageInput { background-color: @bg_elevated; border: 1px solid @border; border-radius: 8px;
        padding: 10px 14px; color: @text_primary; selection-background-color: @accent; }
    #MessageInput:focus { border-color: @accent; }
    #SendButton { background-color: @accent; color: white; border: none; border-radius: 8px; font-size: 16px; }
    #SendButton:hover { background-color: @accent_hover; }
    #TargetBar { text-align: left; padding: 6px 16px; border: none; color: @accent; background: @bg_panel; }

    /* ---------- user bar ---------- */
    #UserBar { background-color: @bg_elevated; border-top: 1px solid @border; }
    #UserBar QLabel { background: transparent; }
    #UserName { font-weight: 600; font-size: 13px; }
    #VSep { background-color: @border_strong; border: none; }
    #Meter { background: @bg_active; border: none; border-radius: 3px; }
    #Meter::chunk { background: @success; border-radius: 3px; }

    QStatusBar { background-color: @bg_deep; color: @text_muted; border-top: 1px solid @border; font-size: 12px; }
    #DebugDock { background-color: @bg_deep; border-top: 1px solid @border_strong; }
    #DebugLog { background-color: #0a0a0a; color: #c8c8c8; border: none; font-size: 12px;
        font-family: "Cascadia Code", "Consolas", "Courier New", monospace; }

    QScrollArea { background: transparent; border: none; }
    QScrollBar:vertical { background: transparent; width: 10px; margin: 0; }
    QScrollBar::handle:vertical { background: @bg_active; border-radius: 5px; min-height: 30px; }
    QScrollBar::handle:vertical:hover { background: @border_strong; }
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
    QSplitter::handle { background: @border; }
    QTreeWidget, QListWidget { font-size: 13px; }
"""


DIALOG_QSS = """
    QDialog { background-color: #141414; color: #f2f2f2; }
    QTabWidget::pane { border: 1px solid #2a2a2a; border-radius: 8px; }
    QTabBar::tab { background: #1e1e1e; color: #a8a8a8; padding: 8px 16px; margin-right: 2px;
                   border-top-left-radius: 6px; border-top-right-radius: 6px; }
    QTabBar::tab:selected { background: #252525; color: #f2f2f2; }
    QGroupBox { background: #181818; border: 1px solid #2a2a2a; border-radius: 10px;
                margin-top: 14px; padding: 16px 12px 12px 12px; font-weight: 600; color: #f2f2f2; }
    QGroupBox::title { subcontrol-origin: margin; left: 14px; padding: 0 6px; color: #a8a8a8; }
    QLabel { background: transparent; }
    QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QTextEdit {
        background: #222; border: 1px solid #333; border-radius: 6px; padding: 6px 10px; color: #f2f2f2;
        selection-background-color: #ff4655; }
    QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus { border-color: #ff4655; }
    QSpinBox::up-button, QSpinBox::down-button, QDoubleSpinBox::up-button, QDoubleSpinBox::down-button { width: 0; border: none; }
    QComboBox::drop-down { border: none; width: 22px; }
    QComboBox QAbstractItemView { background: #222; border: 1px solid #333; selection-background-color: #323232; }
    QCheckBox { color: #f2f2f2; spacing: 8px; background: transparent; }
    QCheckBox:disabled { color: #6b6b6b; }
    QCheckBox::indicator { width: 18px; height: 18px; border: 1px solid #3a3a3a; border-radius: 4px; background: #222; }
    QCheckBox::indicator:checked { background: #ff4655; border-color: #ff4655; }
    QProgressBar { background: #2a2a2a; border: none; border-radius: 4px; }
    QProgressBar::chunk { background: #3dd68c; border-radius: 4px; }
    QPushButton { background: #2a2a2a; border: 1px solid #3a3a3a; border-radius: 8px; padding: 8px 16px; color: #f2f2f2; }
    QPushButton:hover { background: #333; }
    QPushButton:checked { background: #b83540; }
    QPushButton#Primary { background: #ff4655; border: none; color: white; font-weight: 600; }
    QPushButton#Primary:hover { background: #ff5c6a; }
"""


def apply_theme(window: QWidget, theme_name: str = "valorant", accent: str = "#ff4655"):
    family = ensure_fonts_loaded()
    p = PALETTE.copy()
    p["accent"] = accent
    p["accent_hover"] = _lighten(accent, 0.12)
    p["accent_dim"] = _darken(accent, 0.18)
    p["family"] = family
    qss = QSS
    for key in sorted(p, key=len, reverse=True):
        qss = qss.replace(f"@{key}", p[key])
    window.setStyleSheet(qss)


def _lighten(hex_color: str, amount: float) -> str:
    hex_color = hex_color.lstrip("#")
    r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
    r = min(255, int(r + (255 - r) * amount))
    g = min(255, int(g + (255 - g) * amount))
    b = min(255, int(b + (255 - b) * amount))
    return f"#{r:02x}{g:02x}{b:02x}"


def _darken(hex_color: str, amount: float) -> str:
    hex_color = hex_color.lstrip("#")
    r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
    r = max(0, int(r * (1 - amount)))
    g = max(0, int(g * (1 - amount)))
    b = max(0, int(b * (1 - amount)))
    return f"#{r:02x}{g:02x}{b:02x}"
