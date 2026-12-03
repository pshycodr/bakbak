from importlib.metadata import PackageNotFoundError, version

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from models.catalog import get_model_specs
from ui.theme import get_theme, link_html, logo_pixmap
from ui.widgets import SettingCard


def _app_version() -> str:
    try:
        return version("bakbak")
    except PackageNotFoundError:
        return "0.1.0"


class AboutPage(QWidget):
    """About page showing logo, version, and per-model licence notices."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(16)

        hero = QFrame()
        hero.setObjectName("SettingCard")
        hero_row = QHBoxLayout(hero)
        hero_row.setContentsMargins(20, 18, 20, 18)
        hero_row.setSpacing(16)

        logo_lbl = QLabel()
        pix = logo_pixmap(64)
        if not pix.isNull():
            logo_lbl.setPixmap(pix)
        logo_lbl.setFixedSize(64, 64)
        logo_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        info = QVBoxLayout()
        info.setSpacing(4)
        name_lbl = QLabel(f"BakBak  v{_app_version()}")
        name_lbl.setObjectName("PageTitle")
        desc_lbl = QLabel(
            "Local push-to-talk voice dictation for English and Indian languages."
        )
        desc_lbl.setObjectName("PageSubtitle")
        desc_lbl.setWordWrap(True)
        self._repo_link = QLabel(
            link_html(
                "https://github.com/pshycodr/bakbak",
                "Project repository",
                get_theme()["accent"],
            )
        )
        self._repo_link.setObjectName("SettingHelper")
        self._repo_link.setOpenExternalLinks(True)

        info.addWidget(name_lbl)
        info.addWidget(desc_lbl)
        info.addWidget(self._repo_link)
        hero_row.addWidget(logo_lbl)
        hero_row.addLayout(info, 1)
        root.addWidget(hero)

        lic_header = QLabel("MODEL LICENCES")
        lic_header.setObjectName("SectionHeader")
        root.addWidget(lic_header)

        lic_card = SettingCard()
        self._licence_labels: list[tuple[QLabel, str, str]] = []
        accent = get_theme()["accent"]
        for spec in get_model_specs().values():
            row = QWidget()
            col = QVBoxLayout(row)
            col.setContentsMargins(0, 0, 0, 0)
            col.setSpacing(2)
            t = QLabel(f"{spec.title} - {spec.repo}")
            t.setObjectName("SettingTitle")
            l_lbl = QLabel(
                f"{spec.licence_name} - {link_html(spec.licence_url, 'View licence', accent)}"
            )
            l_lbl.setObjectName("SettingHelper")
            l_lbl.setOpenExternalLinks(True)
            self._licence_labels.append((l_lbl, spec.licence_name, spec.licence_url))
            col.addWidget(t)
            col.addWidget(l_lbl)
            lic_card.add_row(row)
        root.addWidget(lic_card)
        root.addStretch(1)

    def set_theme(self, theme: dict[str, str]) -> None:
        accent = theme["accent"]
        self._repo_link.setText(
            link_html(
                "https://github.com/pshycodr/bakbak", "Project repository", accent
            )
        )
        for lbl, name, url in self._licence_labels:
            lbl.setText(f"{name} - {link_html(url, 'View licence', accent)}")
