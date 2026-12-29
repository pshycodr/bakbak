import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QApplication

from constants.settings import Settings
from system.hotkey import HotkeyListener
from ui.pill.context import RenderContext
from ui.pill.controller import PillController
from ui.pill.states.base import StateId
from ui.pill.theme import DARK_PILL

_APP = QApplication.instance() or QApplication([])


class TestHandsFreeSettings(unittest.TestCase):
    def test_defaults_and_sanitize(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            s = Settings(Path(tmp) / "config.json")
            self.assertEqual(s.hands_free_mode, "double_full")
            self.assertEqual(s.hands_free_hotkey, "ctrl+alt+h")
            self.assertEqual(s.hands_free_cancel_mode, "double_esc")
            self.assertEqual(s.hands_free_double_tap_ms, 400)

            changed = s.update(
                hands_free_mode="double_last_key",
                hands_free_hotkey="ctrl+shift+h",
                hands_free_cancel_mode="single_esc",
                hands_free_double_tap_ms=350,
            )
            self.assertIn("hands_free.mode", changed)
            self.assertIn("hands_free.hotkey", changed)
            self.assertIn("hands_free.cancel_mode", changed)
            self.assertIn("hands_free.double_tap_ms", changed)
            self.assertEqual(s.hands_free_mode, "double_last_key")
            self.assertEqual(s.hands_free_hotkey, "ctrl+shift+h")
            self.assertEqual(s.hands_free_cancel_mode, "single_esc")
            self.assertEqual(s.hands_free_double_tap_ms, 350)

            s.apply_snapshot(
                {
                    "hands_free": {
                        "mode": "bogus",
                        "hotkey": "   ",
                        "cancel_mode": "invalid",
                        "double_tap_ms": 99999,
                    }
                }
            )
            self.assertEqual(s.hands_free_mode, "double_full")
            self.assertEqual(s.hands_free_hotkey, "ctrl+alt+h")
            self.assertEqual(s.hands_free_cancel_mode, "double_esc")
            self.assertEqual(s.hands_free_double_tap_ms, 400)

    def test_env_override(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            s = Settings(Path(tmp) / "config.json")
            with patch.dict(os.environ, {"BAKBAK_HANDS_FREE_HOTKEY": "super+space"}):
                self.assertEqual(
                    s.env_override("hands_free_hotkey"), "BAKBAK_HANDS_FREE_HOTKEY"
                )
                self.assertEqual(s.hands_free_hotkey, "super+space")


@unittest.skipUnless(
    sys.platform.startswith("linux"), "evdev hotkey listener is Linux-only"
)
class TestHandsFreeHotkeyListener(unittest.TestCase):
    def test_double_last_key_and_escape(self) -> None:
        from evdev import ecodes

        clock = {"t": 10.0}
        listener = HotkeyListener(
            spec="ctrl+alt+space",
            settings_spec="ctrl+alt+s",
            hands_free_spec="ctrl+alt+h",
            hands_free_mode="double_last_key",
            double_tap_ms=400,
            now_fn=lambda: clock["t"],
        )

        events: list[str] = []
        rel_mods: list[bool] = []
        listener.pressed.connect(lambda: events.append("pressed"))
        listener.released.connect(lambda: events.append("released"))
        listener.released_with_mods.connect(rel_mods.append)
        listener.hands_free_last_key_double.connect(lambda: events.append("hf_double"))
        listener.escape_pressed.connect(lambda: events.append("esc"))

        def send(code: int, value: int, dt: float = 0.0) -> None:
            clock["t"] += dt
            listener._on_key_event(
                SimpleNamespace(type=ecodes.EV_KEY, code=code, value=value)
            )

        send(ecodes.KEY_LEFTCTRL, 1)
        send(ecodes.KEY_LEFTALT, 1)
        send(ecodes.KEY_SPACE, 1, 0.05)
        send(ecodes.KEY_SPACE, 0, 0.1)
        send(ecodes.KEY_SPACE, 1, 0.15)
        self.assertEqual(events, ["pressed", "released", "pressed", "hf_double"])
        self.assertEqual(rel_mods, [True])

        send(ecodes.KEY_LEFTALT, 0, 0.1)
        self.assertEqual(rel_mods, [True, False])

        send(ecodes.KEY_ESC, 1, 0.1)
        self.assertEqual(events[-1], "esc")

    def test_double_last_key_timeout(self) -> None:
        from evdev import ecodes

        clock = {"t": 10.0}
        listener = HotkeyListener(
            spec="ctrl+alt+space",
            settings_spec="ctrl+alt+s",
            hands_free_mode="double_last_key",
            double_tap_ms=300,
            now_fn=lambda: clock["t"],
        )

        double_hits: list[bool] = []
        listener.hands_free_last_key_double.connect(lambda: double_hits.append(True))

        def send(code: int, value: int, dt: float = 0.0) -> None:
            clock["t"] += dt
            listener._on_key_event(
                SimpleNamespace(type=ecodes.EV_KEY, code=code, value=value)
            )

        send(ecodes.KEY_LEFTCTRL, 1)
        send(ecodes.KEY_LEFTALT, 1)
        send(ecodes.KEY_SPACE, 1, 0.05)
        send(ecodes.KEY_SPACE, 0, 0.1)
        send(ecodes.KEY_SPACE, 1, 0.5)
        self.assertEqual(double_hits, [])

    def test_dedicated_hotkey(self) -> None:
        from evdev import ecodes

        listener = HotkeyListener(
            spec="ctrl+alt+space",
            settings_spec="ctrl+alt+s",
            hands_free_spec="ctrl+alt+h",
            hands_free_mode="dedicated_hotkey",
        )

        toggles: list[bool] = []
        listener.hands_free_toggled.connect(lambda: toggles.append(True))

        def send(code: int, value: int) -> None:
            listener._on_key_event(
                SimpleNamespace(type=ecodes.EV_KEY, code=code, value=value)
            )

        send(ecodes.KEY_LEFTCTRL, 1)
        send(ecodes.KEY_LEFTALT, 1)
        send(ecodes.KEY_H, 1)
        send(ecodes.KEY_H, 0)
        self.assertEqual(toggles, [True])

    def test_invalid_hotkey_falls_back_without_crashing(self) -> None:
        from constants.config import HOTKEY, SETTINGS_HOTKEY
        from system.hotkey import parse_chord

        listener = HotkeyListener(
            spec="ctrl+notakey",
            settings_spec="ctrl+alsonotakey",
        )
        self.assertEqual(listener._groups, parse_chord(HOTKEY))
        self.assertEqual(listener._settings_groups, parse_chord(SETTINGS_HOTKEY))

    def test_empty_chord_groups_never_trigger_on_keypress(self) -> None:
        from evdev import ecodes

        listener = HotkeyListener(
            spec="ctrl+alt+space",
            settings_spec="ctrl+alt+s",
        )
        listener._groups = []
        listener._settings_groups = []
        triggered: list[str] = []
        listener.pressed.connect(lambda: triggered.append("pressed"))
        listener.settings_triggered.connect(lambda: triggered.append("settings"))
        listener._on_key_event(
            SimpleNamespace(type=ecodes.EV_KEY, code=ecodes.KEY_A, value=1)
        )
        listener._on_key_event(
            SimpleNamespace(type=ecodes.EV_KEY, code=ecodes.KEY_A, value=0)
        )
        self.assertEqual(triggered, [])

    def test_blocking_io_error_does_not_drop_keyboard_device(self) -> None:
        from unittest.mock import MagicMock, patch

        import evdev

        listener = HotkeyListener(spec="ctrl+alt+space", settings_spec="ctrl+alt+s")
        fake_dev = MagicMock(spec=evdev.InputDevice)
        fake_dev.read.side_effect = BlockingIOError("EAGAIN")
        fake_key = SimpleNamespace(fileobj=fake_dev, data="/dev/input/event0")
        listener._devices = {"/dev/input/event0": fake_dev}

        calls = 0

        def fake_select(timeout: float = 0.2):
            del timeout
            nonlocal calls
            calls += 1
            if calls == 1:
                return [(fake_key, 1)]
            listener._stop_event.set()
            return []

        with (
            patch.object(listener._selector, "select", side_effect=fake_select),
            patch.object(listener._selector, "close"),
            patch.object(listener, "_drop") as drop_mock,
        ):
            listener.run()

        drop_mock.assert_not_called()


class TestHandsFreePillState(unittest.TestCase):
    def test_hands_free_pill_state_renders(self) -> None:
        clock = {"t": 0.0}
        ctrl = PillController(now_fn=lambda: clock["t"])
        ctrl.show(StateId.LISTENING)
        clock["t"] = 0.5
        ctrl.advance(clock["t"])
        self.assertEqual(ctrl.current_state_id, StateId.LISTENING)

        ctrl.enter_hands_free()
        clock["t"] = 1.0
        ctrl.advance(clock["t"])
        self.assertEqual(ctrl.current_state_id, StateId.LISTENING)

        img = QImage(232, 52, QImage.Format.Format_ARGB32_Premultiplied)
        painter = QPainter(img)
        ctx = RenderContext(
            theme=DARK_PILL,
            show_label=True,
            with_background=True,
            level_at=lambda _d: 0.4,
            clock_seconds=clock["t"],
        )
        ctrl.paint(painter, clock["t"], ctx)
        painter.end()
