from importlib.metadata import PackageNotFoundError, version

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from models.catalog import get_model_specs
from ui.theme import logo_pixmap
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
        link_lbl = QLabel(
            '<a href="https://github.com/pshycodr/bakbak">Project repository</a>'
        )
        link_lbl.setObjectName("SettingHelper")
        link_lbl.setOpenExternalLinks(True)

        info.addWidget(name_lbl)
        info.addWidget(desc_lbl)
        info.addWidget(link_lbl)
        hero_row.addWidget(logo_lbl)
        hero_row.addLayout(info, 1)
        root.addWidget(hero)

        lic_header = QLabel("MODEL LICENCES")
        lic_header.setObjectName("SectionHeader")
        root.addWidget(lic_header)

        lic_card = SettingCard()
        for spec in get_model_specs().values():
            row = QWidget()
            col = QVBoxLayout(row)
            col.setContentsMargins(0, 0, 0, 0)
            col.setSpacing(2)
            t = QLabel(f"{spec.title} — {spec.repo}")
            t.setObjectName("SettingTitle")
            l_lbl = QLabel(
                f'{spec.licence_name} — <a href="{spec.licence_url}">View licence</a>'
            )
            l_lbl.setObjectName("SettingHelper")
            l_lbl.setOpenExternalLinks(True)
            col.addWidget(t)
            col.addWidget(l_lbl)
            lic_card.add_row(row)
        root.addWidget(lic_card)
        root.addStretch(1)
