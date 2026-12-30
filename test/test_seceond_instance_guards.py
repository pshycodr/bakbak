import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import PropertyMock, patch

from PySide6.QtCore import QCoreApplication

from system import output
from system.single_instance import SingleInstanceServer, notify_running, server_name


class PasteKeycodeTests(unittest.TestCase):
    def test_super_modifier_produces_valid_ydotool_keycode(self) -> None:
        with patch.object(
            type(output.settings),
            "paste_modifiers",
            new_callable=PropertyMock,
            return_value=("super", "shift"),
        ):
            cmds = output._paste_commands()
        ydotool = next(cmd for cmd in cmds if cmd[0] == "ydotool")
        self.assertIn("125:1", ydotool)
        self.assertIn("125:0", ydotool)
        self.assertIn("42:1", ydotool)
        self.assertIn("42:0", ydotool)

    def test_unknown_modifier_skips_ydotool_without_crash(self) -> None:
        with patch.object(
            type(output.settings),
            "paste_modifiers",
            new_callable=PropertyMock,
            return_value=("hyper",),
        ):
            cmds = output._paste_commands()
        self.assertFalse(any(cmd[0] == "ydotool" for cmd in cmds))
        self.assertTrue(any(cmd[0] == "wtype" for cmd in cmds))
        self.assertTrue(any(cmd[0] == "xdotool" for cmd in cmds))

    def test_deliver_returns_false_when_paste_fails(self) -> None:
        with (
            patch.object(
                type(output.settings),
                "auto_paste",
                new_callable=PropertyMock,
                return_value=True,
            ),
            patch("system.output.copy_to_clipboard", return_value=True),
            patch("system.output.paste", return_value=False),
        ):
            self.assertFalse(output.deliver("hello"))

    def test_deliver_returns_true_when_copy_and_paste_succeed(self) -> None:
        with (
            patch.object(
                type(output.settings),
                "auto_paste",
                new_callable=PropertyMock,
                return_value=True,
            ),
            patch("system.output.copy_to_clipboard", return_value=True),
            patch("system.output.paste", return_value=True),
        ):
            self.assertTrue(output.deliver("hello"))


class SingleInstanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        QCoreApplication.instance() or QCoreApplication([])

    def test_ping_detects_running_instance_without_opening_settings(self) -> None:
        server = SingleInstanceServer()
        self.assertTrue(server.start())
        opened: list[bool] = []
        server.open_settings_requested.connect(lambda: opened.append(True))
        try:
            self.assertTrue(notify_running("ping"))
            QCoreApplication.processEvents()
            self.assertEqual(opened, [])
        finally:
            server.stop()
            server.deleteLater()
            QCoreApplication.processEvents()

    def test_server_name_prefers_xdg_runtime_dir(self) -> None:
        with (
            tempfile.TemporaryDirectory() as runtime_dir,
            patch.dict(os.environ, {"XDG_RUNTIME_DIR": runtime_dir}, clear=False),
        ):
            self.assertEqual(server_name(), str(Path(runtime_dir) / "bakbak-ipc"))

    def test_server_name_falls_back_to_uid_suffix(self) -> None:
        with (
            patch.dict(os.environ, {"XDG_RUNTIME_DIR": ""}, clear=False),
            patch.object(os, "getuid", return_value=4242, create=True),
        ):
            self.assertEqual(server_name(), "bakbak-ipc-4242")

    def test_distinct_users_do_not_collide(self) -> None:
        server_first = SingleInstanceServer()
        server_second = SingleInstanceServer()
        try:
            with (
                patch.dict(os.environ, {"XDG_RUNTIME_DIR": ""}, clear=False),
                patch.object(os, "getuid", return_value=41001, create=True),
            ):
                self.assertTrue(server_first.start())
                self.assertTrue(notify_running("ping"))
            with (
                patch.dict(os.environ, {"XDG_RUNTIME_DIR": ""}, clear=False),
                patch.object(os, "getuid", return_value=41002, create=True),
            ):
                self.assertFalse(notify_running("ping"))
                self.assertTrue(server_second.start())
                self.assertTrue(notify_running("ping"))
        finally:
            server_first.stop()
            server_second.stop()
            server_first.deleteLater()
            server_second.deleteLater()
            QCoreApplication.processEvents()
