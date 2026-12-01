from dataclasses import dataclass

from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QColor, QGuiApplication, QIcon, QPainter, QPalette, QPixmap
from PySide6.QtSvg import QSvgRenderer


@dataclass(frozen=True)
class ThemePalette:
    dark: bool
    bg: str
    sidebar_bg: str
    card_bg: str
    card_border: str
    divider: str
    text: str
    muted: str
    accent: str
    accent_hover: str
    accent_soft: str
    control_bg: str
    control_hover: str
    control_border: str
    danger: str
    danger_hover: str
    toggle_off: str
    knob: str


DARK_PALETTE = ThemePalette(
    dark=True,
    bg="#121318",
    sidebar_bg="#181A20",
    card_bg="#1E2028",
    card_border="#2B2E3A",
    divider="#292C37",
    text="#F2F4F8",
    muted="#9AA1B2",
    accent="#5B82FF",
    accent_hover="#6E91FF",
    accent_soft="rgba(91, 130, 255, 0.16)",
    control_bg="#252833",
    control_hover="#2D3140",
    control_border="#363B4B",
    danger="#E05A5A",
    danger_hover="#EB6B6B",
    toggle_off="#3A3F50",
    knob="#FFFFFF",
)

LIGHT_PALETTE = ThemePalette(
    dark=False,
    bg="#F6F7FA",
    sidebar_bg="#ECEEF4",
    card_bg="#FFFFFF",
    card_border="#DFE3EC",
    divider="#E8EBF2",
    text="#16181F",
    muted="#5E6575",
    accent="#3B66F5",
    accent_hover="#2E56DC",
    accent_soft="rgba(59, 102, 245, 0.12)",
    control_bg="#F2F4F8",
    control_hover="#E8EBF2",
    control_border="#CFD5E2",
    danger="#D14343",
    danger_hover="#BC3535",
    toggle_off="#C5CBD8",
    knob="#FFFFFF",
)

_ICONS = {
    "general": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="12" cy="12" r="3"/>'
        '<path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06'
        "a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09"
        "A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83"
        "l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09"
        "A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83"
        "l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09"
        "a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83"
        "l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.6.77 1.02 1.51 1H21a2 2 0 0 1 0 4h-.09"
        'a1.65 1.65 0 0 0-1.51 1z"/></svg>'
    ),
    "languages": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="12" cy="12" r="9"/>'
        '<path d="M3.6 9h16.8M3.6 15h16.8"/>'
        '<path d="M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/></svg>'
    ),
    "writing": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M12 20h9"/>'
        '<path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z"/></svg>'
    ),
    "audio": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/>'
        '<path d="M19 10v2a7 7 0 0 1-14 0v-2"/>'
        '<line x1="12" y1="19" x2="12" y2="22"/></svg>'
    ),
    "advanced": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<line x1="4" y1="6" x2="20" y2="6"/>'
        '<line x1="4" y1="12" x2="20" y2="12"/>'
        '<line x1="4" y1="18" x2="20" y2="18"/>'
        '<circle cx="9" cy="6" r="2" fill="currentColor"/>'
        '<circle cx="15" cy="12" r="2" fill="currentColor"/>'
        '<circle cx="11" cy="18" r="2" fill="currentColor"/></svg>'
    ),
}


def is_system_dark() -> bool:
    scheme = QGuiApplication.styleHints().colorScheme()
    if scheme == Qt.ColorScheme.Dark:
        return True
    if scheme == Qt.ColorScheme.Light:
        return False
    return QGuiApplication.palette().color(QPalette.ColorRole.Window).lightness() < 128


def get_palette(dark: bool | None = None) -> ThemePalette:
    use_dark = is_system_dark() if dark is None else dark
    return DARK_PALETTE if use_dark else LIGHT_PALETTE


def svg_icon(name: str, color: str, size: int = 18) -> QIcon:
    svg = _ICONS[name].replace("currentColor", color)
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    dpr = max(1.0, QGuiApplication.primaryScreen().devicePixelRatio())
    px = int(size * dpr)
    pixmap = QPixmap(px, px)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    pixmap.setDevicePixelRatio(dpr)
    return QIcon(pixmap)


def build_stylesheet(palette: ThemePalette) -> str:
    return f"""
    QMainWindow, QWidget#SettingsRoot {{
        background-color: {palette.bg};
        color: {palette.text};
        font-size: 15px;
    }}
    QWidget#Sidebar {{
        background-color: {palette.sidebar_bg};
        border-right: 1px solid {palette.card_border};
    }}
    QLabel#SidebarBrand {{
        font-size: 20px;
        font-weight: 700;
        color: {palette.text};
        padding: 4px 10px;
    }}
    QLabel#SidebarSubtitle {{
        font-size: 13px;
        color: {palette.muted};
        padding: 0px 10px 10px 10px;
    }}
    QPushButton#NavButton {{
        text-align: left;
        padding: 11px 14px;
        border-radius: 10px;
        border: 2px solid transparent;
        background-color: transparent;
        color: {palette.muted};
        font-size: 14px;
        font-weight: 500;
    }}
    QPushButton#NavButton:hover {{
        background-color: {palette.control_bg};
        color: {palette.text};
    }}
    QPushButton#NavButton[active="true"] {{
        background-color: {palette.accent_soft};
        color: {palette.accent};
        font-weight: 600;
    }}
    QPushButton#NavButton:focus {{
        border: 2px solid {palette.accent};
    }}
    QScrollArea, QWidget#ScrollContent {{
        background-color: {palette.bg};
        border: none;
    }}
    QLabel#PageTitle {{
        font-size: 24px;
        font-weight: 700;
        color: {palette.text};
    }}
    QLabel#PageSubtitle {{
        font-size: 14px;
        color: {palette.muted};
    }}
    QLabel#SectionTitle {{
        font-size: 13px;
        font-weight: 600;
        color: {palette.muted};
        padding-top: 4px;
    }}
    QFrame#SettingCard {{
        background-color: {palette.card_bg};
        border: 1px solid {palette.card_border};
        border-radius: 12px;
    }}
    QFrame#CardDivider {{
        background-color: {palette.divider};
        border: none;
        max-height: 1px;
        min-height: 1px;
    }}
    QLabel#SettingTitle {{
        font-size: 15px;
        font-weight: 600;
        color: {palette.text};
    }}
    QLabel#SettingHelper {{
        font-size: 13px;
        color: {palette.muted};
    }}
    QLabel#EnvBadge {{
        font-size: 12px;
        font-weight: 600;
        color: {palette.accent};
        background-color: {palette.accent_soft};
        border-radius: 6px;
        padding: 3px 9px;
    }}
    QLabel#StatusNote {{
        font-size: 12px;
        color: {palette.muted};
    }}
    QComboBox, QSpinBox, QPushButton#ControlButton {{
        background-color: {palette.control_bg};
        color: {palette.text};
        border: 1px solid {palette.control_border};
        border-radius: 8px;
        padding: 8px 14px;
        min-height: 24px;
        font-size: 14px;
    }}
    QComboBox {{
        min-width: 190px;
    }}
    QComboBox:hover, QSpinBox:hover, QPushButton#ControlButton:hover {{
        background-color: {palette.control_hover};
    }}
    QComboBox:focus, QSpinBox:focus, QPushButton#ControlButton:focus {{
        border: 2px solid {palette.accent};
    }}
    QComboBox:disabled, QSpinBox:disabled, QPushButton#ControlButton:disabled {{
        color: {palette.muted};
        opacity: 0.65;
    }}
    QComboBox::drop-down {{
        border: none;
        width: 20px;
    }}
    QComboBox QAbstractItemView {{
        background-color: {palette.card_bg};
        color: {palette.text};
        border: 1px solid {palette.card_border};
        selection-background-color: {palette.accent_soft};
        selection-color: {palette.text};
        outline: none;
    }}
    QPushButton#ControlButton[recording="true"] {{
        border: 2px solid {palette.accent};
        background-color: {palette.accent_soft};
        color: {palette.accent};
        font-weight: 600;
    }}
    QPushButton#DangerButton {{
        background-color: {palette.danger};
        color: #FFFFFF;
        border: 2px solid transparent;
        border-radius: 8px;
        padding: 9px 16px;
        font-size: 14px;
        font-weight: 600;
    }}
    QPushButton#DangerButton:hover {{
        background-color: {palette.danger_hover};
    }}
    QPushButton#DangerButton:focus {{
        border: 2px solid {palette.text};
    }}
    QFrame#LangCard {{
        background-color: {palette.card_bg};
        border: 1px solid {palette.card_border};
        border-radius: 10px;
    }}
    QFrame#LangCard[checked="true"] {{
        border: 1px solid {palette.accent};
        background-color: {palette.accent_soft};
    }}
    QCheckBox {{
        color: {palette.text};
        spacing: 10px;
        font-size: 14px;
        font-weight: 500;
    }}
    QCheckBox::indicator {{
        width: 18px;
        height: 18px;
    }}
    QCheckBox:focus {{
        outline: none;
    }}
    QScrollBar:vertical {{
        background: transparent;
        width: 8px;
        margin: 2px;
    }}
    QScrollBar::handle:vertical {{
        background: {palette.toggle_off};
        border-radius: 4px;
        min-height: 24px;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
    }}
    """


def palette_color(qcolor_hex: str) -> QColor:
    return QColor(qcolor_hex)
