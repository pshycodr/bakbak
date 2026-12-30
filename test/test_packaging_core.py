import subprocess
import sys
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

from constants.version import get_version
from system import autostart
from system.paths import (
    assets_dir,
    cache_search_roots,
    registry_path,
    user_config_dir,
    user_models_dir,
)
from system.self_test import run_self_test


class PackagingCoreTests(unittest.TestCase):
    def test_version_matches_pyproject(self) -> None:
        raw = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))
        self.assertEqual(get_version(), raw["project"]["version"])

    def test_cache_search_roots_excludes_cwd_cache_when_frozen(self) -> None:
        m_dir = Path("/tmp/models")
        src_roots = cache_search_roots(m_dir)
        self.assertIn(Path(".cache/huggingface"), src_roots)

        with patch("system.paths.is_frozen", return_value=True):
            frozen_roots = cache_search_roots(m_dir)
        self.assertNotIn(Path(".cache/huggingface"), frozen_roots)
        self.assertIn(m_dir, frozen_roots)
        self.assertIn(Path.home() / ".cache" / "huggingface", frozen_roots)

    def test_bundled_paths_and_user_dirs_exist_or_resolve(self) -> None:
        self.assertTrue((assets_dir() / "logo.png").is_file())
        self.assertTrue(registry_path().is_file())
        self.assertEqual(user_config_dir().name, "bakbak")
        self.assertTrue(str(user_models_dir()))

    def test_self_test_and_cli_flags(self) -> None:
        self.assertEqual(run_self_test(), 0)
        v_out = subprocess.check_output(
            [sys.executable, "src/main.py", "--version"], text=True
        ).strip()
        self.assertEqual(v_out, f"bakbak {get_version()}")
        s_proc = subprocess.run(
            [sys.executable, "src/main.py", "--self-test"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(s_proc.returncode, 0, s_proc.stderr)
        self.assertIn("self-test ok", s_proc.stdout)

    def test_autostart_exec_line_prefers_appimage_and_frozen(self) -> None:
        with patch.dict(
            "os.environ", {"APPIMAGE": "/opt/BakBak.AppImage"}, clear=False
        ):
            self.assertEqual(autostart._exec_line(), '"/opt/BakBak.AppImage"')

        with (
            patch.dict("os.environ", {}, clear=False),
            patch("os.environ.get", return_value=None),
            patch("shutil.which", return_value="/usr/bin/bakbak"),
            patch("system.autostart.is_frozen", return_value=True),
        ):
            self.assertEqual(
                autostart._exec_line(), f'"{Path(sys.executable).resolve()}"'
            )

    def test_sync_autostart_writes_and_removes_desktop_file(self) -> None:
        import tempfile

        with (
            tempfile.TemporaryDirectory() as temp_dir,
            patch("system.autostart.sys.platform", "linux"),
            patch("system.autostart.is_supported", return_value=True),
            patch(
                "system.autostart.QStandardPaths.writableLocation",
                return_value=temp_dir,
            ),
        ):
            desktop = Path(temp_dir) / "autostart" / "bakbak.desktop"
            autostart.sync_autostart(True)
            self.assertTrue(desktop.is_file())
            content = desktop.read_text(encoding="utf-8")
            self.assertIn("[Desktop Entry]", content)
            self.assertIn("Hidden=false", content)
            self.assertIn("StartupNotify=false", content)
            self.assertIn("X-GNOME-Autostart-enabled=true", content)
            autostart.sync_autostart(False)
            self.assertFalse(desktop.exists())


class OutputEnvironmentTests(unittest.TestCase):
    def test_paste_and_clipboard_subprocesses_do_not_inherit_ld_library_path(
        self,
    ) -> None:
        from system import output

        environments: list[dict[str, str]] = []

        def fake_run(
            cmd: list[str], **kwargs: object
        ) -> subprocess.CompletedProcess[bytes]:
            env = kwargs.get("env")
            assert isinstance(env, dict)
            environments.append(env)
            return subprocess.CompletedProcess(cmd, 0, b"", b"")

        with (
            patch("system.output.sys.platform", "linux"),
            patch.dict(
                "os.environ",
                {
                    "LD_LIBRARY_PATH": "/tmp/bundled-libs",
                    "WAYLAND_DISPLAY": "wayland-0",
                },
                clear=False,
            ),
            patch("system.output.shutil.which", return_value="/usr/bin/tool"),
            patch("system.output.subprocess.run", side_effect=fake_run),
        ):
            output.copy_to_clipboard("hello")
            output.paste()

        self.assertTrue(environments)
        for env in environments:
            self.assertNotIn("LD_LIBRARY_PATH", env)
