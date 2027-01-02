from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QGuiApplication, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

INK = "#06162A"
CREAM = "#FAF7EC"
GREEN_DEEP = "#3ACC74"
GREEN = "#42D784"
MINT = "#50EFA7"
SEAFOAM = "#7BF9B5"
GREEN_LIGHT = "#AFF9BA"
PALE_MINT = "#D7FCD9"
LIME = "#8AF857"
CORAL = "#FF6B6B"
FOREST = "#1F8A4C"

DARK: dict[str, str] = {
    "bg": INK,
    "surface": "#0C2038",
    "surface2": "#112843",
    "text": CREAM,
    "muted": "#9CA9BC",
    "line": "rgba(250,247,236,0.13)",
    "accent": MINT,
    "accent_fill": MINT,
    "on_accent": INK,
    "error": CORAL,
}

LIGHT: dict[str, str] = {
    "bg": CREAM,
    "surface": "#FFFFFF",
    "surface2": "#F2EEDF",
    "text": INK,
    "muted": "#566175",
    "line": "rgba(6,22,42,0.12)",
    "accent": FOREST,
    "accent_fill": GREEN_DEEP,
    "on_accent": INK,
    "error": "#E5484D",
}

THEME_MODES = ("system", "dark", "light")

_ICONS = {
    "models": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8'
        'a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z"/>'
        '<path d="m3.3 7 8.7 5 8.7-5"/>'
        '<path d="M12 22V12"/></svg>'
    ),
    "pipeline": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="5" cy="6" r="2.5"/>'
        '<circle cx="19" cy="6" r="2.5"/>'
        '<circle cx="12" cy="18" r="2.5"/>'
        '<path d="M7.5 6h9"/>'
        '<path d="M6.4 8.1 10.6 15.9"/>'
        '<path d="M17.6 8.1 13.4 15.9"/></svg>'
    ),
    "labs": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M9 3h6"/>'
        '<path d="M10 3v5.6L5.1 17.5A2 2 0 0 0 6.8 20.5h10.4a2 2 0 0 0 1.7-3L14 8.6V3"/>'
        '<path d="M7.5 14.5h9"/></svg>'
    ),
    "term": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<rect x="3" y="4" width="18" height="16" rx="2"/>'
        '<path d="m7 9 3 3-3 3"/>'
        '<path d="M13 15h4"/></svg>'
    ),
    "pen": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M4 20l4-1L19 8l-3-3L5 16z"/>'
        '<path d="M13 20h7"/></svg>'
    ),
    "shield": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/>'
        '<path d="M9 12l2 2 4-4"/></svg>'
    ),
    "bolt": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M13 3L5 14h6l-1 7 8-11h-6z"/></svg>'
    ),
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
    "about": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="12" cy="12" r="9"/>'
        '<line x1="12" y1="16" x2="12" y2="12"/>'
        '<circle cx="12" cy="8" r="0.8" fill="currentColor"/></svg>'
    ),
    "close": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M18 6 6 18"/>'
        '<path d="m6 6 12 12"/></svg>'
    ),
    "download": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M12 4v11M7 11l5 5 5-5M5 20h14"/></svg>'
    ),
    "cancel": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M7 7l10 10M17 7L7 17"/></svg>'
    ),
    "delete": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/></svg>'
    ),
    "retry": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/></svg>'
    ),
    "arrow": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M9 5l7 7-7 7"/></svg>'
    ),
    "minus": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M5 12h14"/></svg>'
    ),
    "plus": (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M12 5v14M5 12h14"/></svg>'
    ),
}


from system.paths import assets_dir as _assets_dir


def app_icon() -> QIcon:
    icon = QIcon()
    icons_dir = _assets_dir() / "icons"
    for size in (16, 24, 32, 48, 64, 128, 256, 512):
        path = icons_dir / f"logo-{size}.png"
        if path.exists():
            icon.addFile(str(path))
    if icon.isNull():
        fallback = _assets_dir() / "logo.png"
        if fallback.exists():
            icon.addFile(str(fallback))
    return icon


def logo_pixmap(size: int) -> QPixmap:
    path = _assets_dir() / "logo.png"
    if not path.exists():
        return QPixmap()
    pix = QPixmap(str(path))
    if pix.isNull():
        return QPixmap()
    return pix.scaled(
        size,
        size,
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )


def is_system_dark() -> bool:
    app = QGuiApplication.instance()
    if isinstance(app, QGuiApplication):
        hints = app.styleHints()
        scheme = hints.colorScheme()
        if scheme == Qt.ColorScheme.Dark:
            return True
        if scheme == Qt.ColorScheme.Light:
            return False
        return app.palette().window().color().lightnessF() < 0.5
    return True


def is_dark_theme(mode: str = "system") -> bool:
    if mode == "dark":
        return True
    if mode == "light":
        return False
    return is_system_dark()


def get_theme(mode: str = "system") -> dict[str, str]:
    return DARK if is_dark_theme(mode) else LIGHT


def link_html(url: str, label: str, color: str) -> str:
    return f'<a href="{url}" style="color: {color}; text-decoration: underline;">{label}</a>'


def svg_icon(name: str, color: str, size: int = 20) -> QIcon:
    svg = _ICONS.get(name, "")
    if not svg:
        return QIcon()
    data = QByteArray(svg.replace("currentColor", color).encode("utf-8"))
    renderer = QSvgRenderer(data)
    pix = QPixmap(size, size)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    renderer.render(painter)
    painter.end()
    return QIcon(pix)


def build_stylesheet(theme: dict[str, str]) -> str:
    return f"""
QMainWindow, QWidget#SettingsRoot, QWidget#PageScrollContent, QWidget#PageScrollViewport, QWidget#WizardRoot {{
    background-color: {theme["bg"]};
    color: {theme["text"]};
    font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
    font-size: 14px;
}}

QFrame#Sidebar {{
    background-color: {theme["surface"]};
    border-right: 1px solid {theme["line"]};
}}

QLabel {{
    color: {theme["text"]};
}}

QLabel#AppTitle {{
    font-size: 18px;
    font-weight: 700;
    color: {theme["text"]};
}}

QLabel#AppSubtitle {{
    font-size: 12px;
    color: {theme["muted"]};
}}

QPushButton#NavButton {{
    text-align: left;
    padding: 12px 16px;
    border-radius: 12px;
    border: 1px solid transparent;
    background-color: transparent;
    color: {theme["muted"]};
    font-size: 14px;
    font-weight: 500;
}}

QPushButton#NavButton:hover {{
    background-color: {theme["surface2"]};
    color: {theme["text"]};
}}

QPushButton#NavButton[active="true"] {{
    background-color: {theme["surface2"]};
    border: 1px solid {theme["accent"]};
    color: {theme["text"]};
    font-weight: 600;
}}

QPushButton#NavButton:focus {{
    border: 2px solid {theme["accent"]};
    outline: none;
}}

QScrollArea#PageScroll {{
    border: none;
    background-color: {theme["bg"]};
}}

QLabel#PageTitle {{
    font-size: 24px;
    font-weight: 700;
    color: {theme["text"]};
}}

QLabel#PageSubtitle {{
    font-size: 14px;
    color: {theme["muted"]};
}}

QLabel#SectionHeader {{
    font-size: 12px;
    font-weight: 600;
    color: {theme["muted"]};
    letter-spacing: 0.6px;
}}

QLabel#SectionHeading {{
    font-size: 14px;
    font-weight: 600;
    color: {theme["text"]};
}}

QLabel#Helper {{
    font-size: 12px;
    color: {theme["muted"]};
}}

QFrame#SettingCard, QFrame#SurfaceCard, QFrame#RoutingCard, QFrame#Card {{
    background-color: {theme["surface"]};
    border: 1px solid {theme["line"]};
    border-radius: 12px;
}}

QFrame#Surface2Card {{
    background-color: {theme["surface2"]};
    border: 1px solid {theme["line"]};
    border-radius: 12px;
}}

QFrame#WarningBanner {{
    background-color: {theme["surface2"]};
    border: 1px solid {theme["accent"]};
    border-radius: 12px;
}}

QFrame#CardDivider {{
    background-color: {theme["line"]};
    border: none;
    min-height: 1px;
    max-height: 1px;
}}

QFrame#FooterBar {{
    background-color: {theme["surface"]};
    border-top: 1px solid {theme["line"]};
}}

QFrame#TopCloseBar {{
    background-color: {theme["surface2"]};
    border-bottom: 1px solid {theme["line"]};
}}

QPushButton#TopCloseButton {{
    background-color: transparent;
    color: {theme["text"]};
    border: 1px solid transparent;
    border-radius: 8px;
    padding: 4px 10px;
    font-size: 13px;
    font-weight: 600;
}}

QPushButton#TopCloseButton:hover {{
    background-color: {theme["surface"]};
    border: 1px solid {theme["error"]};
    color: {theme["error"]};
}}

QPushButton#TopCloseButton:focus {{
    border: 2px solid {theme["accent"]};
    outline: none;
}}

QLabel#SettingTitle {{
    font-size: 15px;
    font-weight: 600;
    color: {theme["text"]};
}}

QLabel#FieldLabel {{
    font-size: 13px;
    font-weight: 500;
    color: {theme["text"]};
}}

QLabel#SettingHelper {{
    font-size: 13px;
    font-weight: 400;
    color: {theme["muted"]};
}}

QLabel#MutedNote {{
    font-size: 12px;
    font-weight: 400;
    color: {theme["muted"]};
}}

QFrame#LabsCard {{
    background-color: {theme["surface"]};
    border: 1px solid {theme["line"]};
    border-radius: 14px;
}}

QFrame#LabsFeatureCard {{
    background-color: {theme["surface"]};
    border: 1px solid {theme["line"]};
    border-radius: 12px;
}}

QFrame#LabsFeatureCard[active="true"] {{
    border: 1px solid {theme["accent"]};
}}

QLineEdit#LabsSearch {{
    background-color: {theme["surface"]};
    color: {theme["text"]};
    border: 1px solid {theme["line"]};
    border-radius: 9px;
    padding: 5px 12px;
    min-height: 22px;
    font-size: 13px;
}}

QLineEdit#LabsSearch:hover {{
    border: 1px solid {theme["muted"]};
}}

QLineEdit#LabsSearch:focus {{
    border: 2px solid {theme["accent"]};
    padding: 4px 11px;
    outline: none;
}}

QPushButton#LabsChip {{
    background-color: {theme["surface2"]};
    color: {theme["muted"]};
    border: 1px solid {theme["line"]};
    border-radius: 14px;
    padding: 4px 12px;
    font-size: 12.5px;
    font-weight: 500;
}}

QPushButton#LabsChip:hover {{
    color: {theme["text"]};
    border: 1px solid {theme["muted"]};
}}

QPushButton#LabsChip:checked {{
    background-color: {theme["text"]};
    color: {theme["bg"]};
    border: 1px solid {theme["text"]};
    font-weight: 600;
}}

QPushButton#LabsChip:focus {{
    border: 2px solid {theme["accent"]};
    outline: none;
}}

QPushButton#LabsSectionToggle {{
    background-color: transparent;
    color: {theme["text"]};
    border: none;
    padding: 2px 4px;
    text-align: left;
    font-size: 14px;
    font-weight: 600;
}}

QPushButton#LabsSectionToggle:hover {{
    color: {theme["accent"]};
}}

QLabel#LabsCardTitle {{
    font-size: 14px;
    font-weight: 600;
    color: {theme["text"]};
}}

QLabel#LabsCardDesc {{
    font-size: 12.5px;
    font-weight: 400;
    color: {theme["muted"]};
}}

QLabel#LabsEmptyState {{
    font-size: 13px;
    font-weight: 400;
    color: {theme["muted"]};
    padding: 28px 16px;
}}

QPushButton#LabsLinkButton {{
    background-color: transparent;
    color: {theme["accent"]};
    border: none;
    padding: 2px 6px;
    border-radius: 6px;
    font-size: 12px;
    font-weight: 600;
}}

QPushButton#LabsLinkButton:hover {{
    background-color: {theme["surface2"]};
}}

QPushButton#LabsLinkButton:focus {{
    border: 1px solid {theme["accent"]};
    outline: none;
}}

QCheckBox#LabsCheckbox {{
    spacing: 8px;
    color: {theme["text"]};
    font-size: 13px;
    font-weight: 500;
}}

QCheckBox#LabsCheckbox:disabled {{
    color: {theme["muted"]};
}}

QLineEdit#LabsInput, QComboBox#LabsSelect {{
    background-color: {theme["surface"]};
    color: {theme["text"]};
    border: 1px solid {theme["line"]};
    border-radius: 9px;
    padding: 6px 12px;
    min-height: 22px;
    font-size: 13px;
    font-weight: 400;
    selection-background-color: {theme["accent_fill"]};
    selection-color: {theme["on_accent"]};
}}

QLineEdit#LabsInput:hover, QComboBox#LabsSelect:hover {{
    border: 1px solid {theme["muted"]};
}}

QLineEdit#LabsInput:focus, QComboBox#LabsSelect:focus {{
    border: 2px solid {theme["accent"]};
    padding: 5px 11px;
    outline: none;
}}

QFrame#LabsSegmentTrack {{
    background-color: {theme["surface2"]};
    border: 1px solid {theme["line"]};
    border-radius: 9px;
}}

QPushButton#LabsSegmentOption {{
    background-color: transparent;
    color: {theme["muted"]};
    border: 1px solid transparent;
    border-radius: 7px;
    padding: 4px 12px;
    min-height: 20px;
    font-size: 12.5px;
    font-weight: 500;
}}

QPushButton#LabsSegmentOption:hover {{
    color: {theme["text"]};
}}

QPushButton#LabsSegmentOption:checked {{
    background-color: {theme["surface"]};
    color: {theme["text"]};
    border: 1px solid {theme["line"]};
    font-weight: 600;
}}

QPushButton#LabsSegmentOption:pressed {{
    background-color: {theme["bg"]};
}}

QPushButton#LabsSegmentOption:focus {{
    border: 2px solid {theme["accent"]};
    outline: none;
}}

QLabel#EnvBadge, QLabel#StatusPill {{
    font-size: 12px;
    font-weight: 600;
    color: {theme["accent"]};
    background-color: {theme["surface2"]};
    border: 1px solid {theme["line"]};
    border-radius: 8px;
    padding: 3px 9px;
}}

QLabel#StatusPill[state="installed"] {{
    color: {theme["on_accent"]};
    background-color: {theme["accent_fill"]};
    border: 1px solid {theme["accent_fill"]};
}}

QLabel#StatusPill[state="failed"] {{
    color: {theme["error"]};
    border: 1px solid {theme["error"]};
}}

QLabel#StatusNote {{
    font-size: 12px;
    color: {theme["accent"]};
    padding-top: 2px;
}}

QLabel#InlineError, QLabel#ErrorLabel {{
    font-size: 13px;
    font-weight: 500;
    color: {theme["error"]};
}}

QComboBox, QSpinBox, QLineEdit, QPushButton#ControlButton {{
    background-color: {theme["surface2"]};
    color: {theme["text"]};
    border: 1px solid {theme["line"]};
    border-radius: 10px;
    padding: 8px 14px;
    min-height: 20px;
    font-size: 14px;
}}

QComboBox:hover, QSpinBox:hover, QLineEdit:hover, QPushButton#ControlButton:hover {{
    border: 1px solid {theme["accent"]};
}}

QComboBox:focus, QSpinBox:focus, QLineEdit:focus, QPushButton#ControlButton:focus {{
    border: 2px solid {theme["accent"]};
    outline: none;
}}

QComboBox:disabled, QSpinBox:disabled, QLineEdit:disabled, QPushButton#ControlButton:disabled {{
    color: {theme["muted"]};
    background-color: {theme["surface"]};
}}

QFrame#StepperFrame {{
    background-color: {theme["surface2"]};
    border: 1px solid {theme["line"]};
    border-radius: 10px;
    padding: 1px;
}}

QFrame#StepperFrame:hover {{
    border: 1px solid {theme["accent"]};
}}

QFrame#StepperFrame[focused="true"] {{
    border: 2px solid {theme["accent"]};
    padding: 0px;
}}

QSpinBox#StepperInput {{
    background-color: transparent;
    color: {theme["text"]};
    border: none;
    border-radius: 0px;
    padding: 0px 4px;
    min-height: 0px;
    font-size: 13.5px;
    font-weight: 500;
    selection-background-color: {theme["accent_fill"]};
    selection-color: {theme["on_accent"]};
}}

QSpinBox#StepperInput:focus {{
    border: none;
    outline: none;
}}

QSpinBox#StepperInput:disabled {{
    background-color: transparent;
    color: {theme["muted"]};
}}

QPushButton#StepperDec, QPushButton#StepperInc {{
    background-color: transparent;
    border: none;
    padding: 0px;
    min-height: 0px;
    color: {theme["text"]};
}}

QPushButton#StepperDec {{
    border-top-left-radius: 8px;
    border-bottom-left-radius: 8px;
    border-right: 1px solid {theme["line"]};
}}

QPushButton#StepperInc {{
    border-top-right-radius: 8px;
    border-bottom-right-radius: 8px;
    border-left: 1px solid {theme["line"]};
}}

QPushButton#StepperDec:hover, QPushButton#StepperInc:hover {{
    background-color: {theme["surface"]};
}}

QPushButton#StepperDec:pressed, QPushButton#StepperInc:pressed {{
    background-color: {theme["bg"]};
}}

QPushButton#StepperDec:focus, QPushButton#StepperInc:focus {{
    border: 2px solid {theme["accent"]};
    outline: none;
}}

QPushButton#StepperDec:disabled, QPushButton#StepperInc:disabled {{
    background-color: transparent;
    color: {theme["muted"]};
}}

QSpinBox::up-button, QSpinBox::down-button {{
    subcontrol-origin: border;
    width: 22px;
    background-color: transparent;
    border: none;
    border-left: 1px solid {theme["line"]};
}}

QSpinBox::up-button {{
    subcontrol-position: top right;
    border-top-right-radius: 9px;
    border-bottom: 1px solid {theme["line"]};
}}

QSpinBox::down-button {{
    subcontrol-position: bottom right;
    border-bottom-right-radius: 9px;
}}

QSpinBox::up-button:hover, QSpinBox::down-button:hover {{
    background-color: {theme["surface"]};
}}

QSpinBox::up-arrow {{
    image: none;
    width: 0px;
    height: 0px;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-bottom: 5px solid {theme["text"]};
}}

QSpinBox::down-arrow {{
    image: none;
    width: 0px;
    height: 0px;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 5px solid {theme["text"]};
}}

QSpinBox::up-arrow:disabled, QSpinBox::up-arrow:off {{
    border-bottom-color: {theme["muted"]};
}}

QSpinBox::down-arrow:disabled, QSpinBox::down-arrow:off {{
    border-top-color: {theme["muted"]};
}}

QPushButton#ControlButton[recording="true"] {{
    border: 2px solid {theme["accent"]};
    color: {theme["accent"]};
}}

QPushButton#PrimaryButton {{
    background-color: {theme["accent_fill"]};
    color: {theme["on_accent"]};
    border: 1px solid {theme["accent_fill"]};
    border-radius: 10px;
    padding: 9px 18px;
    min-height: 20px;
    font-size: 14px;
    font-weight: 600;
}}

QPushButton#PrimaryButton:hover {{
    border: 1px solid {theme["text"]};
}}

QPushButton#PrimaryButton:focus {{
    border: 2px solid {theme["text"]};
    outline: none;
}}

QPushButton#PrimaryButton:disabled {{
    background-color: {theme["surface2"]};
    color: {theme["muted"]};
    border: 1px solid {theme["line"]};
}}

QPushButton#SegmentButton {{
    background-color: {theme["surface2"]};
    color: {theme["muted"]};
    border: 1px solid {theme["line"]};
    border-radius: 10px;
    padding: 8px 14px;
    font-size: 13px;
    font-weight: 600;
}}

QPushButton#SegmentButton:checked {{
    background-color: {theme["accent_fill"]};
    color: {theme["on_accent"]};
    border: 1px solid {theme["accent_fill"]};
}}

QPushButton#SegmentButton:focus {{
    border: 2px solid {theme["accent"]};
    outline: none;
}}

QPushButton#SegmentButton:disabled {{
    color: {theme["muted"]};
    background-color: {theme["surface"]};
}}

QPushButton#DangerButton {{
    background-color: {theme["surface2"]};
    color: {theme["error"]};
    border: 1px solid {theme["error"]};
    border-radius: 10px;
    padding: 8px 14px;
    font-size: 13px;
    font-weight: 600;
}}

QPushButton#DangerButton:focus {{
    border: 2px solid {theme["accent"]};
    outline: none;
}}

QPushButton#DangerButton:disabled {{
    color: {theme["muted"]};
    border: 1px solid {theme["line"]};
}}

QComboBox::drop-down {{
    border: none;
    width: 24px;
}}

QComboBox QAbstractItemView {{
    background-color: {theme["surface"]};
    color: {theme["text"]};
    border: 1px solid {theme["line"]};
    selection-background-color: {theme["surface2"]};
    selection-color: {theme["accent"]};
}}

QFrame#LangTile {{
    background-color: {theme["surface"]};
    border: 1px solid {theme["line"]};
    border-radius: 12px;
}}

QFrame#LangTile[checked="true"] {{
    background-color: {theme["surface2"]};
    border: 1px solid {theme["accent"]};
}}

QCheckBox {{
    spacing: 10px;
    color: {theme["text"]};
    font-size: 14px;
    font-weight: 500;
}}

QCheckBox:focus {{
    border: 1px solid {theme["accent"]};
    border-radius: 8px;
}}

QCheckBox::indicator {{
    width: 18px;
    height: 18px;
    border-radius: 6px;
    border: 1px solid {theme["muted"]};
    background-color: {theme["surface2"]};
}}

QCheckBox::indicator:checked {{
    background-color: {theme["accent_fill"]};
    border: 1px solid {theme["accent_fill"]};
}}

QProgressBar {{
    background-color: {theme["surface2"]};
    border: 1px solid {theme["line"]};
    border-radius: 6px;
    height: 10px;
    text-align: center;
}}

QProgressBar::chunk {{
    background-color: {theme["accent_fill"]};
    border-radius: 5px;
}}

QScrollBar:vertical {{
    background: transparent;
    width: 10px;
    margin: 4px 2px 4px 2px;
}}

QScrollBar::handle:vertical {{
    background: {theme["line"]};
    border-radius: 5px;
    min-height: 30px;
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}

QScrollBar:horizontal {{
    background: transparent;
    height: 10px;
    margin: 2px 4px 2px 4px;
}}

QScrollBar::handle:horizontal {{
    background: {theme["line"]};
    border-radius: 5px;
    min-width: 30px;
}}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0px;
}}

QPushButton#IconButton, QPushButton#IconButtonFlat {{
    min-width: 32px;
    max-width: 32px;
    min-height: 32px;
    max-height: 32px;
    border-radius: 16px;
    padding: 0px;
    color: {theme["text"]};
}}

QPushButton#IconButton {{
    background-color: {theme["surface"]};
    border: 1px solid {theme["line"]};
}}

QPushButton#IconButtonFlat {{
    background-color: transparent;
    border: 1px solid transparent;
}}

QPushButton#IconButton:hover, QPushButton#IconButtonFlat:hover {{
    border: 1px solid {theme["accent"]};
    color: {theme["accent"]};
    background-color: {theme["surface2"]};
}}

QPushButton#IconButton:focus, QPushButton#IconButtonFlat:focus {{
    border: 2px solid {theme["accent"]};
    outline: none;
}}

QPushButton#IconButton:disabled, QPushButton#IconButtonFlat:disabled {{
    color: {theme["muted"]};
    background-color: transparent;
}}

QPushButton#SortHeader {{
    background-color: transparent;
    border: none;
    color: {theme["muted"]};
    font-size: 11px;
    font-weight: 700;
    text-align: left;
    padding: 6px 4px;
}}

QPushButton#SortHeader:hover {{
    color: {theme["accent"]};
}}

QLabel#TableHeader {{
    color: {theme["muted"]};
    font-size: 11px;
    font-weight: 700;
    padding: 6px 4px;
}}

QFrame#TableRow {{
    background-color: transparent;
    border-top: 1px solid {theme["line"]};
}}

QFrame#TableRow:hover, QFrame#TableRow[selected="true"] {{
    background-color: {theme["surface2"]};
}}

QWidget#Scrim {{
    background-color: rgba(3, 11, 21, 0.35);
}}

QFrame#DetailsDrawer {{
    background-color: {theme["bg"]};
    border-left: 1px solid {theme["line"]};
}}

QFrame#DrawerHeader {{
    background-color: {theme["surface"]};
    border-bottom: 1px solid {theme["line"]};
}}

QLabel#StatusPill[state="ok"] {{
    color: {theme["accent"]};
}}

QLabel#StatusPill[state="no"] {{
    color: {theme["error"]};
    border: 1px solid {theme["error"]};
}}

QMessageBox {{
    background-color: {theme["surface"]};
    color: {theme["text"]};
}}
"""
