import unittest
from unittest.mock import PropertyMock, patch

from PySide6.QtCore import QCoreApplication

from system import output
from system.single_instance import SingleInstanceServer, notify_running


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
