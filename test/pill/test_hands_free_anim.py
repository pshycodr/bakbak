import os
import unittest

if not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QApplication

from ui.pill.constants import PILL_H, PILL_W
from ui.pill.context import RenderContext
from ui.pill.controller import PillController
from ui.pill.draw.shapes import pill_clip_path
from ui.pill.handsfree.constants import (
    ARMED_FADE_IN_SECONDS,
    ARMED_TOTAL_SECONDS,
    ARMED_WINDOW_SECONDS,
    ENTER_SECONDS,
    EXIT_DWELL_SECONDS,
    EXIT_SECONDS,
)
from ui.pill.handsfree.frame import (
    HandsFreeFrame,
    armed_amount,
    armed_countdown,
    hands_free_amount,
)
from ui.pill.states.base import StateId
from ui.pill.states.cancelled import CancelledState
from ui.pill.states.listening import ListeningState
from ui.pill.theme import DARK_PILL, LIGHT_PILL, PillTheme

_APP = QApplication.instance() or QApplication([])
_CORNERS = ((0, 0), (PILL_W - 1, 0), (0, PILL_H - 1), (PILL_W - 1, PILL_H - 1))


def _render_scene(
    state: ListeningState | CancelledState,
    frame: HandsFreeFrame,
    theme: PillTheme,
    show_label: bool,
    clock_seconds: float = 3.5,
) -> QImage:
    image = QImage(PILL_W, PILL_H, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    painter.setClipPath(pill_clip_path())
    ctx = RenderContext(
        theme=theme,
        show_label=show_label,
        with_background=True,
        level_at=lambda _delay: 0.55,
        clock_seconds=clock_seconds,
        hands_free=frame,
    )
    state.paint(painter, clock_seconds, ctx)
    painter.end()
    return image


class HandsFreeAmountTests(unittest.TestCase):
    def test_hands_free_amount_enter_and_exit(self) -> None:
        self.assertEqual(hands_free_amount(None, None), 0.0)
        self.assertAlmostEqual(hands_free_amount(0.0, None), 0.0)
        self.assertAlmostEqual(hands_free_amount(ENTER_SECONDS, None), 1.0)
        self.assertAlmostEqual(hands_free_amount(1.0, 0.0), 1.0)
        self.assertAlmostEqual(hands_free_amount(1.0, EXIT_SECONDS / 2.0), 0.5)
        self.assertAlmostEqual(hands_free_amount(1.0, EXIT_SECONDS), 0.0)

    def test_armed_amount_and_countdown(self) -> None:
        self.assertAlmostEqual(armed_amount(0.0), 0.0)
        self.assertAlmostEqual(armed_amount(ARMED_FADE_IN_SECONDS), 1.0)
        self.assertAlmostEqual(armed_amount(ARMED_WINDOW_SECONDS), 1.0)
        self.assertAlmostEqual(armed_amount(ARMED_TOTAL_SECONDS), 0.0)
        self.assertAlmostEqual(armed_countdown(0.0), 0.0)
        self.assertAlmostEqual(armed_countdown(ARMED_WINDOW_SECONDS / 2.0), 0.5)
        self.assertAlmostEqual(armed_countdown(ARMED_WINDOW_SECONDS), 1.0)
        self.assertAlmostEqual(armed_countdown(ARMED_TOTAL_SECONDS), 1.0)


class HandsFreeRenderTests(unittest.TestCase):
    def _assert_valid_image(self, image: QImage) -> None:
        self.assertFalse(image.isNull())
        for x, y in _CORNERS:
            self.assertEqual(image.pixelColor(x, y).alpha(), 0)
        self.assertGreater(image.pixelColor(PILL_W // 2, PILL_H // 2).alpha(), 0)

    def test_all_scenes_render_inside_pill(self) -> None:
        listening = ListeningState()
        cancelled = CancelledState()
        scenes: list[tuple[ListeningState | CancelledState, HandsFreeFrame]] = [
            (listening, HandsFreeFrame(enter_seconds=t))
            for t in (0.0, 0.1, 0.25, 0.45, 1.0, 3.0)
        ]
        scenes.extend(
            (listening, HandsFreeFrame(enter_seconds=6.0, exit_seconds=t))
            for t in (0.1, 0.2, 0.4)
        )
        scenes.extend(
            (listening, HandsFreeFrame(enter_seconds=6.0, armed_seconds=t))
            for t in (0.1, 0.25, 0.6, 1.1, 1.25, 1.45)
        )
        for cancel_t in (0.0, 0.1, 0.25, 0.4, 0.6, 1.0, 2.0):
            scenes.append(
                (cancelled, HandsFreeFrame(enter_seconds=6.0, cancel_seconds=cancel_t))
            )
            scenes.append((cancelled, HandsFreeFrame(cancel_seconds=cancel_t)))

        for theme in (DARK_PILL, LIGHT_PILL):
            for show_label in (True, False):
                for state, frame in scenes:
                    self._assert_valid_image(
                        _render_scene(state, frame, theme, show_label)
                    )


class HandsFreeControllerTests(unittest.TestCase):
    def test_enter_during_invocation_applies_on_listening(self) -> None:
        clock = {"t": 0.0}
        ctrl = PillController(now_fn=lambda: clock["t"])
        ctrl.show(StateId.INVOCATION)
        ctrl.enter_hands_free()
        self.assertEqual(ctrl.current_state_id, StateId.INVOCATION)
        self.assertIsNone(ctrl._build_hands_free_frame(clock["t"]))

        clock["t"] = 1.1
        ctrl.show(StateId.LISTENING)
        frame = ctrl._build_hands_free_frame(clock["t"])
        self.assertIsNotNone(frame)
        assert frame is not None
        self.assertAlmostEqual(frame.enter_seconds or 0.0, 0.0)

    def test_exit_holds_listening_for_dwell(self) -> None:
        clock = {"t": 0.0}
        ctrl = PillController(now_fn=lambda: clock["t"])
        ctrl.show(StateId.LISTENING)
        ctrl.enter_hands_free()
        clock["t"] = 1.0
        ctrl.exit_hands_free()
        ctrl.show(StateId.TRANSCRIBING)
        self.assertEqual(ctrl.current_state_id, StateId.LISTENING)
        self.assertFalse(ctrl.is_transitioning)

        clock["t"] = 1.0 + EXIT_DWELL_SECONDS - 0.01
        ctrl.advance(clock["t"])
        self.assertFalse(ctrl.is_transitioning)

        clock["t"] = 1.0 + EXIT_DWELL_SECONDS + 0.01
        ctrl.advance(clock["t"])
        self.assertTrue(ctrl.is_transitioning)

    def test_immediate_enter_skips_invocation(self) -> None:
        clock = {"t": 0.0}
        ctrl = PillController(now_fn=lambda: clock["t"])
        ctrl.show(StateId.INVOCATION)
        ctrl.enter_hands_free(immediate=True)
        self.assertEqual(ctrl.current_state_id, StateId.LISTENING)
        frame = ctrl._build_hands_free_frame(clock["t"])
        self.assertIsNotNone(frame)
        assert frame is not None
        self.assertAlmostEqual(frame.enter_seconds or 0.0, 0.0)

    def test_cancel_clears_queue_and_new_invocation_resets(self) -> None:
        clock = {"t": 0.0}
        ctrl = PillController(now_fn=lambda: clock["t"])
        ctrl.show(StateId.LISTENING)
        ctrl.enter_hands_free()
        ctrl.arm_cancel()
        clock["t"] = 0.2
        ctrl.show(StateId.TRANSCRIBING)
        ctrl.cancel_transcript()
        self.assertEqual(ctrl.current_state_id, StateId.CANCELLED)

        ctrl.show(StateId.INVOCATION)
        self.assertEqual(ctrl.current_state_id, StateId.INVOCATION)
        self.assertIsNone(ctrl._build_hands_free_frame(clock["t"]))

    def test_arm_during_invocation_expires_after_window(self) -> None:
        clock = {"t": 0.0}
        ctrl = PillController(now_fn=lambda: clock["t"])
        ctrl.show(StateId.INVOCATION)
        ctrl.arm_cancel()
        clock["t"] = 1.6
        ctrl.show(StateId.LISTENING)
        frame = ctrl._build_hands_free_frame(clock["t"])
        self.assertIsNone(frame)
