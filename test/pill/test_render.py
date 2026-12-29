import os
import unittest

if not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QApplication

from ui.pill.constants import PILL_H, PILL_W
from ui.pill.context import RenderContext
from ui.pill.draw.shapes import pill_clip_path, polyline_prefix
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

_APP = QApplication.instance() or QApplication([])

_STATES = (
    InvocationState,
    LoadingState,
    ListeningState,
    CleaningState,
    TranscribingState,
    FormattingState,
    DoneState,
    ErrorState,
    NoSpeechState,
)
_U_VALUES = (0.0, 0.1, 0.3, 0.6, 1.0, 1.5, 2.5)
_CORNERS = ((0, 0), (PILL_W - 1, 0), (0, PILL_H - 1), (PILL_W - 1, PILL_H - 1))


def _render(state, u: float, theme: PillTheme) -> QImage:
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
        level_at=lambda _d: 0.4,
        progress=0.5,
    )
    state.paint(p, u, ctx)
    p.end()
    return img


def _mean_channel_diff(a: QImage, b: QImage) -> float:
    total = 0
    for y in range(PILL_H):
        for x in range(PILL_W):
            ca = a.pixelColor(x, y)
            cb = b.pixelColor(x, y)
            total += (
                abs(ca.red() - cb.red())
                + abs(ca.green() - cb.green())
                + abs(ca.blue() - cb.blue())
                + abs(ca.alpha() - cb.alpha())
            )
    return total / (PILL_W * PILL_H * 4)


class RenderSanityTests(unittest.TestCase):
    def test_polyline_prefix_lengths(self) -> None:
        pts = [(0.0, 0.0), (3.0, 4.0), (15.0, 4.0)]
        self.assertAlmostEqual(polyline_prefix(pts, 0.0).length(), 0.0, places=5)
        self.assertAlmostEqual(polyline_prefix(pts, 0.5).length(), 8.5, places=5)
        self.assertAlmostEqual(polyline_prefix(pts, 1.0).length(), 17.0, places=5)

    def test_all_states_render_inside_pill_for_both_themes(self) -> None:
        for theme in (DARK_PILL, LIGHT_PILL):
            for cls in _STATES:
                state = cls()
                for u in _U_VALUES:
                    img = _render(state, u, theme)
                    self.assertGreater(
                        img.pixelColor(PILL_W // 2, PILL_H // 2).alpha(), 0
                    )
                    for cx, cy in _CORNERS:
                        self.assertEqual(img.pixelColor(cx, cy).alpha(), 0)

    def test_transition_endpoints_match_states(self) -> None:
        old_s = ListeningState()
        new_s = CleaningState()
        for theme in (DARK_PILL, LIGHT_PILL):
            expected_start = _render(old_s, 0.4, theme)
            expected_end = _render(new_s, 0.2, theme)
            trans = SlideTransition()
            ctx = RenderContext(
                theme=theme,
                show_label=True,
                with_background=False,
                level_at=lambda _d: 0.4,
                progress=0.5,
            )

            imgs: list[QImage] = []
            for p_val in (0.0, 0.5, 1.0):
                img = QImage(PILL_W, PILL_H, QImage.Format.Format_ARGB32_Premultiplied)
                img.fill(Qt.GlobalColor.transparent)
                p = QPainter(img)
                p.setRenderHint(QPainter.RenderHint.Antialiasing)
                p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
                p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
                trans.paint(p, old_s, 0.4, ctx, new_s, 0.2, ctx, p_val, dpr=1.0)
                p.end()
                for cx, cy in _CORNERS:
                    self.assertEqual(img.pixelColor(cx, cy).alpha(), 0)
                imgs.append(img)

            self.assertLess(_mean_channel_diff(imgs[0], expected_start), 1.0)
            self.assertLess(_mean_channel_diff(imgs[2], expected_end), 1.0)

    def test_done_state_renders_custom_label_and_overlay_forwards_it(self) -> None:
        from unittest.mock import patch

        from ui.overlay import Bubble

        img = QImage(PILL_W, PILL_H, QImage.Format.Format_ARGB32_Premultiplied)
        img.fill(Qt.GlobalColor.transparent)
        painter = QPainter(img)
        try:
            ctx = RenderContext(
                theme=DARK_PILL,
                show_label=True,
                with_background=True,
                level_at=lambda _d: 0.4,
                label_override="Copied",
            )
            with patch("ui.pill.states.done.draw_label") as draw_label_mock:
                DoneState().paint(painter, 1.0, ctx)
        finally:
            painter.end()
        self.assertEqual(draw_label_mock.call_args.args[2], "Copied")

        bubble = Bubble()
        try:
            with patch.object(bubble.pill, "show_state") as show_state_mock:
                bubble.show_done("Copied")
            self.assertEqual(show_state_mock.call_args.kwargs["label"], "Copied")
        finally:
            bubble.hide_now()
            bubble.deleteLater()


if __name__ == "__main__":
    unittest.main()
