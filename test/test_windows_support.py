import ctypes
import importlib.util
import struct
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from system import autostart, post_process
from system.autostart_win32 import (
    APP_VALUE_NAME,
    RUN_REGISTRY_PATH,
    sync_autostart_win32,
)
from system.hardware_win32 import read_cpu_info_win32, read_nvidia_gpu_win32
from system.hotkey_state import ChordConfig, ChordTracker
from system.hotkey_win32_keys import (
    VK_ESCAPE,
    parse_win32_chord,
    safe_parse_win32_chord,
)
from system.output_win32 import (
    VK_CONTROL,
    VK_SHIFT,
    VK_V,
    _Input,
    build_paste_key_events,
    map_paste_vk_codes,
)
from ui.onboarding.utils import folder_picker

REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_build_nuitka() -> types.ModuleType:
    script_path = REPO_ROOT / "scripts" / "build_nuitka.py"
    spec = importlib.util.spec_from_file_location("build_nuitka", script_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class WindowsBuildScriptTests(unittest.TestCase):
    def test_windows_args_include_exe_icon_and_no_console(self) -> None:
        module = _load_build_nuitka()
        with tempfile.TemporaryDirectory() as temp_dir:
            version_file = Path(temp_dir) / "VERSION"
            version_file.write_text("1.1.2\n", encoding="utf-8")
            with patch.dict("os.environ", {"BAKBAK_NUITKA_JOBS": "2"}, clear=False):
                args = module.build_nuitka_args(
                    REPO_ROOT,
                    Path(temp_dir),
                    version_file,
                    [],
                    target_platform="win32",
                )
        self.assertIn("--output-filename=bakbak.exe", args)
        self.assertIn("--windows-console-mode=disable", args)
        self.assertIn("--jobs=2", args)
        self.assertNotIn("--include-package-data=sounddevice", args)
        self.assertNotIn("--include-package-data=soundfile", args)
        self.assertTrue(
            any(
                arg.startswith("--windows-icon-from-ico=")
                and arg.endswith("bakbak.ico")
                for arg in args
            )
        )
        plugin_arg = next(
            arg for arg in args if arg.startswith("--noinclude-qt-plugins=")
        )
        self.assertNotIn("qeglfs", plugin_arg)
        self.assertIn("qpdf", plugin_arg)

    def test_linux_args_keep_linux_filename_and_qt_exclusions(self) -> None:
        module = _load_build_nuitka()
        with tempfile.TemporaryDirectory() as temp_dir:
            version_file = Path(temp_dir) / "VERSION"
            version_file.write_text("1.1.2\n", encoding="utf-8")
            args = module.build_nuitka_args(
                REPO_ROOT,
                Path(temp_dir),
                version_file,
                [],
                target_platform="linux",
            )
        self.assertIn("--output-filename=bakbak", args)
        self.assertNotIn("--windows-console-mode=disable", args)
        plugin_arg = next(
            arg for arg in args if arg.startswith("--noinclude-qt-plugins=")
        )
        self.assertIn("qeglfs", plugin_arg)


class WindowsPostProcessAndFolderPickerTests(unittest.TestCase):
    def test_split_command_preserves_windows_backslashes_and_spaces(self) -> None:
        command = r'"C:\Program Files\My Tool\run.exe" --in "C:\Users\A B\file.txt"'
        self.assertEqual(
            post_process._split_command(command, is_windows=True),
            [
                r"C:\Program Files\My Tool\run.exe",
                "--in",
                r"C:\Users\A B\file.txt",
            ],
        )

    def test_folder_picker_skips_cli_on_non_linux(self) -> None:
        with (
            patch.object(folder_picker.sys, "platform", "win32"),
            patch.object(folder_picker.subprocess, "run") as run_mock,
        ):
            handled, chosen = folder_picker._pick_via_cli("Pick", "C:\\")
        self.assertFalse(handled)
        self.assertIsNone(chosen)
        run_mock.assert_not_called()

    def test_folder_picker_does_not_import_qtdbus_at_module_level(self) -> None:
        source = (
            REPO_ROOT / "src" / "ui" / "onboarding" / "utils" / "folder_picker.py"
        ).read_text(encoding="utf-8")
        lines = source.splitlines()
        top_level_imports = [line for line in lines[:20] if "QtDBus" in line]
        self.assertEqual(top_level_imports, [])


class WindowsHardwareAndAutostartTests(unittest.TestCase):
    def test_read_cpu_info_win32_uses_registry(self) -> None:
        fake_key = MagicMock()
        fake_key.__enter__.return_value = fake_key
        fake_winreg = types.SimpleNamespace(
            HKEY_LOCAL_MACHINE="HKLM",
            OpenKey=MagicMock(return_value=fake_key),
            QueryValueEx=MagicMock(return_value=("AMD Ryzen 7 7840U", 1)),
        )
        with patch.dict(sys.modules, {"winreg": fake_winreg}):
            info = read_cpu_info_win32()
        self.assertEqual(info.model, "AMD Ryzen 7 7840U")
        self.assertGreater(info.logical_cores, 0)
        self.assertGreater(info.physical_cores, 0)

    def test_read_nvidia_gpu_win32_parses_output(self) -> None:
        with (
            patch("system.hardware_win32.shutil.which", return_value="nvidia-smi.exe"),
            patch(
                "system.hardware_win32.subprocess.check_output",
                return_value="NVIDIA GeForce RTX 4060\n",
            ) as check_mock,
        ):
            has_gpu, name = read_nvidia_gpu_win32()
        self.assertTrue(has_gpu)
        self.assertEqual(name, "NVIDIA GeForce RTX 4060")
        self.assertIn("creationflags", check_mock.call_args.kwargs)

    def test_autostart_supported_on_linux_and_windows(self) -> None:
        with patch.object(autostart.sys, "platform", "win32"):
            self.assertTrue(autostart.is_supported())
        with patch.object(autostart.sys, "platform", "linux"):
            self.assertTrue(autostart.is_supported())

    def test_sync_autostart_win32_sets_and_deletes_registry_value(self) -> None:
        fake_key = MagicMock()
        fake_key.__enter__.return_value = fake_key
        fake_winreg = types.SimpleNamespace(
            HKEY_CURRENT_USER="HKCU",
            KEY_SET_VALUE=2,
            REG_SZ=1,
            CreateKeyEx=MagicMock(return_value=fake_key),
            OpenKey=MagicMock(return_value=fake_key),
            SetValueEx=MagicMock(),
            DeleteValue=MagicMock(),
        )
        with patch.dict(sys.modules, {"winreg": fake_winreg}):
            sync_autostart_win32('"C:\\BakBak\\bakbak.exe"', is_enabled=True)
            fake_winreg.CreateKeyEx.assert_called_once_with(
                "HKCU", RUN_REGISTRY_PATH, 0, 2
            )
            fake_winreg.SetValueEx.assert_called_once_with(
                fake_key, APP_VALUE_NAME, 0, 1, '"C:\\BakBak\\bakbak.exe"'
            )

            sync_autostart_win32('"C:\\BakBak\\bakbak.exe"', is_enabled=False)
            fake_winreg.DeleteValue.assert_called_once_with(fake_key, APP_VALUE_NAME)


class WindowsOutputAndHotkeyTests(unittest.TestCase):
    def test_paste_key_events_order_and_input_struct_size(self) -> None:
        self.assertEqual(map_paste_vk_codes(["ctrl", "shift"]), [VK_CONTROL, VK_SHIFT])
        self.assertEqual(
            build_paste_key_events(["ctrl", "shift"]),
            [
                (VK_CONTROL, False),
                (VK_SHIFT, False),
                (VK_V, False),
                (VK_V, True),
                (VK_SHIFT, True),
                (VK_CONTROL, True),
            ],
        )
        if ctypes.sizeof(ctypes.c_void_p) == 8:
            self.assertEqual(ctypes.sizeof(_Input), 40)

    def test_parse_win32_chord_and_fallback(self) -> None:
        groups = parse_win32_chord("ctrl+alt+space")
        self.assertEqual(len(groups), 3)
        self.assertIn(0xA2, groups[0])
        self.assertIn(0xA4, groups[1])
        self.assertEqual(groups[2], frozenset((0x20,)))

        fn_groups = parse_win32_chord("super+f12")
        self.assertEqual(fn_groups[1], frozenset((0x7B,)))
        self.assertEqual(parse_win32_chord("esc"), [frozenset((VK_ESCAPE,))])

        with self.assertRaises(ValueError):
            parse_win32_chord("ctrl+notakey")

        fallback = safe_parse_win32_chord("ctrl+notakey", "ctrl+alt+space")
        self.assertEqual(fallback, groups)

    def test_chord_tracker_double_last_key_and_clear_held(self) -> None:
        config = ChordConfig(
            groups=parse_win32_chord("ctrl+alt+space"),
            settings_groups=parse_win32_chord("ctrl+alt+s"),
            hands_free_groups=parse_win32_chord("ctrl+alt+h"),
            hands_free_mode="double_last_key",
            double_tap_seconds=0.4,
        )
        tracker = ChordTracker(config)
        tracker.held.update((0xA2, 0xA4, 0x20))
        self.assertEqual(
            tracker.update(now=1.0, trigger_code=0x20, is_down=True), ["pressed"]
        )
        tracker.held.discard(0x20)
        self.assertEqual(
            tracker.update(now=1.1, trigger_code=0x20, is_down=False),
            ["released_only_last_key"],
        )
        tracker.held.add(0x20)
        self.assertEqual(
            tracker.update(now=1.2, trigger_code=0x20, is_down=True),
            ["pressed", "hands_free_last_key_double"],
        )
        self.assertEqual(tracker.clear_held(1.5), ["released"])


class WindowsPackagingArtifactsTests(unittest.TestCase):
    def test_ico_contains_seven_square_png_frames(self) -> None:
        raw = (REPO_ROOT / "assets" / "icons" / "bakbak.ico").read_bytes()
        reserved, icon_type, count = struct.unpack("<HHH", raw[:6])
        self.assertEqual((reserved, icon_type, count), (0, 1, 7))
        expected_sizes = [16, 24, 32, 48, 64, 128, 256]
        found_sizes: list[int] = []
        for index in range(count):
            entry_offset = 6 + index * 16
            width, height, _, _, _, _, size, offset = struct.unpack(
                "<BBBBHHII", raw[entry_offset : entry_offset + 16]
            )
            found_sizes.append(256 if width == 0 else width)
            self.assertEqual(width, height)
            frame = raw[offset : offset + size]
            self.assertEqual(frame[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(found_sizes, expected_sizes)

    def test_inno_setup_and_workflow_have_required_settings(self) -> None:
        iss = (REPO_ROOT / "packaging" / "windows" / "bakbak.iss").read_text(
            encoding="utf-8"
        )
        for token in (
            "PrivilegesRequired=lowest",
            "UsePreviousAppDir=yes",
            "CloseApplications=yes",
            "WizardStyle=modern",
            "AppId={{",
            "LICENSE",
            "THIRD_PARTY_NOTICES",
        ):
            self.assertIn(token, iss)

        workflow = (
            REPO_ROOT / ".github" / "workflows" / "build-windows.yml"
        ).read_text(encoding="utf-8")
        for token in (
            "workflow_dispatch:",
            "windows-latest",
            "CMAKE_ARGS:",
            "DGGML_NATIVE=OFF",
            "BAKBAK_NUITKA_JOBS",
            "bakbak.exe",
            "--self-test",
            "VERYSILENT",
        ):
            self.assertIn(token, workflow)


if __name__ == "__main__":
    unittest.main()
