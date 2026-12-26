import math
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter
from PySide6.QtWidgets import QApplication

from ui.pill.constants import PILL_H, PILL_W
from ui.pill.context import RenderContext
from ui.pill.draw.shapes import pill_clip_path
from ui.pill.handsfree.frame import HandsFreeFrame
from ui.pill.states.cancelled import CancelledState
from ui.pill.states.listening import ListeningState
from ui.pill.theme import DARK_PILL, LIGHT_PILL, PillTheme

CELL_PAD_X = 14
CELL_PAD_Y = 12
LABEL_H = 18
COLS = 4
BG_COLOR = QColor("#2a2d3e")
CAPTION_COLOR = QColor("#cfd6e4")


def _synthetic_mic(t: float) -> float:
    env = 0.55 + 0.45 * math.sin(t * 1.3) * math.sin(t * 0.47 + 1.2)
    syl = 0.55 * abs(math.sin(t * 4.7)) + 0.45 * abs(math.sin(t * 7.9 + 1.0))
    return min(1.0, max(0.0, 0.1 + env * 0.9 * syl))


def _render_cell(
    state: ListeningState | CancelledState,
    frame: HandsFreeFrame,
    theme: PillTheme,
    clock_seconds: float,
) -> QImage:
    image = QImage(PILL_W, PILL_H, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    painter.setClipPath(pill_clip_path())
    ctx = RenderContext(
        theme=theme,
        show_label=True,
        with_background=True,
        level_at=lambda delay: _synthetic_mic(clock_seconds - delay),
        clock_seconds=clock_seconds,
        hands_free=frame,
    )
    state.paint(painter, clock_seconds, ctx)
    painter.end()
    return image


def _build_entries() -> list[
    tuple[str, ListeningState | CancelledState, HandsFreeFrame, float]
]:
    listening = ListeningState()
    cancelled = CancelledState()
    entries: list[
        tuple[str, ListeningState | CancelledState, HandsFreeFrame, float]
    ] = []
    for t in (0.05, 0.15, 0.25, 0.35, 0.45, 0.70, 1.30):
        entries.append(
            (f"enter {t:.2f}s", listening, HandsFreeFrame(enter_seconds=t), 3.4 + t)
        )
    for t in (0.08, 0.20, 0.32, 0.40):
        entries.append(
            (
                f"exit {t:.2f}s",
                listening,
                HandsFreeFrame(enter_seconds=6.0, exit_seconds=t),
                9.4 + t,
            )
        )
    for t in (0.08, 0.20, 0.60, 1.10, 1.25, 1.40):
        entries.append(
            (
                f"armed {t:.2f}s",
                listening,
                HandsFreeFrame(enter_seconds=6.0, armed_seconds=t),
                9.4,
            )
        )
    for t in (0.05, 0.15, 0.30, 0.45, 0.60, 1.00):
        entries.append(
            (
                f"cancel {t:.2f}s",
                cancelled,
                HandsFreeFrame(enter_seconds=6.0, cancel_seconds=t),
                9.4,
            )
        )
    return entries


def _render_sheet(theme: PillTheme, out_path: Path) -> None:
    entries = _build_entries()
    rows = math.ceil(len(entries) / COLS)
    cell_w = PILL_W + CELL_PAD_X * 2
    cell_h = PILL_H + LABEL_H + CELL_PAD_Y * 2
    sheet = QImage(
        cell_w * COLS, cell_h * rows, QImage.Format.Format_ARGB32_Premultiplied
    )
    sheet.fill(BG_COLOR)
    painter = QPainter(sheet)
    font = QFont()
    font.setPixelSize(11)
    painter.setFont(font)
    for idx, (caption, state, frame, clock_s) in enumerate(entries):
        col = idx % COLS
        row = idx // COLS
        x = col * cell_w + CELL_PAD_X
        y = row * cell_h + CELL_PAD_Y
        painter.drawImage(x, y, _render_cell(state, frame, theme, clock_s))
        painter.setPen(CAPTION_COLOR)
        painter.drawText(x, y + PILL_H + 14, caption)
    painter.end()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(str(out_path))


def main() -> None:
    _app = QApplication.instance() or QApplication([])
    out_dir = Path(__file__).resolve().parents[1] / "reports" / "pill"
    _render_sheet(DARK_PILL, out_dir / "hands_free_dark.png")
    _render_sheet(LIGHT_PILL, out_dir / "hands_free_light.png")
    print(f"Wrote preview sheets to {out_dir}")


if __name__ == "__main__":
    main()
