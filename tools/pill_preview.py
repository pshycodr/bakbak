import os
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import QApplication

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ui.pill.constants import PILL_H, PILL_W
from ui.pill.context import RenderContext
from ui.pill.draw.shapes import pill_clip_path
from ui.pill.states.base import PillState
from ui.pill.states.cleaning import CleaningState
from ui.pill.states.done import DoneState
from ui.pill.states.error import ErrorState
from ui.pill.states.formatting import FormattingState
from ui.pill.states.invocation import InvocationState
from ui.pill.states.listening import ListeningState
from ui.pill.states.loading import LoadingState
from ui.pill.states.no_speech import NoSpeechState
from ui.pill.states.transcribing import TranscribingState
from ui.pill.theme import DARK_PILL, LIGHT_PILL, PillTheme
from ui.pill.transition import SlideTransition

PAD = 12
LABEL_W = 110


def _render_state(
    state: PillState,
    u: float,
    theme: PillTheme,
    level: float = 0.0,
    progress: float | None = None,
) -> QImage:
    img = QImage(PILL_W, PILL_H, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    p.setClipPath(pill_clip_path())
    ctx = RenderContext(
        theme=theme,
        show_label=True,
        with_background=True,
        level_at=lambda _d: level,
        progress=progress,
    )
    state.paint(p, u, ctx)
    p.end()
    return img


def _render_transition(p_val: float, theme: PillTheme) -> QImage:
    img = QImage(PILL_W, PILL_H, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    ctx = RenderContext(
        theme=theme,
        show_label=True,
        with_background=False,
        level_at=lambda _d: 0.4,
    )
    SlideTransition().paint(
        p, ListeningState(), 0.5, ctx, CleaningState(), 0.3, ctx, p_val, dpr=1.0
    )
    p.end()
    return img


def _build_rows(theme: PillTheme) -> list[tuple[str, list[QImage]]]:
    return [
        (
            "Invocation",
            [
                _render_state(InvocationState(), u, theme)
                for u in (0.1, 0.3, 0.5, 0.8, 1.1)
            ],
        ),
        (
            "Loading",
            [
                _render_state(LoadingState(), u, theme, progress=prog)
                for u, prog in ((0.5, 0.25), (1.5, 0.65), (2.5, 0.95), (0.6, None))
            ],
        ),
        (
            "Listening",
            [
                _render_state(ListeningState(), 0.5, theme, level=0.05),
                _render_state(ListeningState(), 0.5, theme, level=0.95),
            ],
        ),
        (
            "Cleaning",
            [_render_state(CleaningState(), u, theme) for u in (0.3, 0.9, 1.5)],
        ),
        (
            "Transcribing",
            [_render_state(TranscribingState(), u, theme) for u in (0.5, 1.2)],
        ),
        (
            "Formatting",
            [_render_state(FormattingState(), u, theme) for u in (0.5, 1.2, 2.0)],
        ),
        (
            "Done",
            [_render_state(DoneState(), u, theme) for u in (0.3, 0.7, 1.0, 2.0)],
        ),
        (
            "Error",
            [_render_state(ErrorState(), u, theme) for u in (0.2, 0.5, 1.4)],
        ),
        (
            "No speech",
            [_render_state(NoSpeechState(), u, theme) for u in (0.2, 0.7)],
        ),
        (
            "Transition",
            [_render_transition(p, theme) for p in (0.0, 0.25, 0.5, 0.75, 1.0)],
        ),
    ]


def render_sheet(theme: PillTheme, out_path: Path) -> None:
    rows = _build_rows(theme)
    max_cols = max(len(imgs) for _, imgs in rows)
    width = LABEL_W + max_cols * (PILL_W + PAD) + PAD
    height = len(rows) * (PILL_H + PAD) + PAD
    sheet = QImage(width, height, QImage.Format.Format_ARGB32_Premultiplied)
    sheet.fill(QColor(22, 26, 34) if theme is DARK_PILL else QColor(232, 228, 218))

    painter = QPainter(sheet)
    painter.setPen(theme.fg)
    for r_idx, (name, imgs) in enumerate(rows):
        y = PAD + r_idx * (PILL_H + PAD)
        painter.drawText(
            PAD, y, LABEL_W - PAD, PILL_H, Qt.AlignmentFlag.AlignVCenter, name
        )
        for c_idx, img in enumerate(imgs):
            x = LABEL_W + c_idx * (PILL_W + PAD)
            painter.drawImage(x, y, img)
    painter.end()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(str(out_path))


def main() -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    _app = QApplication.instance() or QApplication([])
    out_dir = Path("reports/pill")
    render_sheet(DARK_PILL, out_dir / "preview_dark.png")
    render_sheet(LIGHT_PILL, out_dir / "preview_light.png")


if __name__ == "__main__":
    main()
