import argparse
import importlib.util
import os
import subprocess
import sys
import tomllib
from pathlib import Path

PACKAGES = (
    "app",
    "audio",
    "bakbak",
    "constants",
    "core",
    "models",
    "numpy.core",
    "schemas",
    "system",
    "ui",
)

PACKAGE_DATA = (
    "faster_whisper",
    "onnx_asr",
    "sherpa_onnx",
)

WINDOWS_OPTIONAL_PACKAGE_DATA = (
    "_sounddevice_data",
    "_soundfile_data",
)

EXCLUDED_IMPORTS = (
    "torch",
    "transformers",
    "PySide6.QtPdf",
    "PySide6.QtPrintSupport",
    "PySide6.QtWebEngineCore",
    "PySide6.QtWebEngineWidgets",
)

COMMON_EXCLUDED_QT_PLUGINS = (
    "printsupport",
    "qpdf",
    "qvkkhrdisplay",
    "qvnc",
)

LINUX_EXCLUDED_QT_PLUGINS = (
    "egldeviceintegrations",
    "qeglfs",
    "qlinuxfb",
    "qminimalegl",
)


def _write_version_file(root: Path, output_dir: Path) -> Path:
    data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    version = str(data["project"]["version"])
    version_file = output_dir / "VERSION"
    version_file.write_text(f"{version}\n", encoding="utf-8")
    return version_file


def _default_jobs() -> int:
    cpu_count = os.cpu_count() or 4
    override = os.environ.get("BAKBAK_NUITKA_JOBS", "").strip()
    if override.isdigit() and int(override) > 0:
        return min(int(override), cpu_count)
    if os.environ.get("CI") or os.environ.get("GITHUB_ACTIONS"):
        return cpu_count
    return min(4, cpu_count)


def _excluded_qt_plugins(target_platform: str) -> tuple[str, ...]:
    if target_platform.startswith("linux"):
        return (*COMMON_EXCLUDED_QT_PLUGINS, *LINUX_EXCLUDED_QT_PLUGINS)
    return COMMON_EXCLUDED_QT_PLUGINS


def _output_filename(target_platform: str) -> str:
    return "bakbak.exe" if target_platform == "win32" else "bakbak"


def _package_data_list(target_platform: str) -> list[str]:
    items = list(PACKAGE_DATA)
    if target_platform == "win32":
        for pkg in WINDOWS_OPTIONAL_PACKAGE_DATA:
            spec = importlib.util.find_spec(pkg)
            if (
                spec is not None
                and spec.submodule_search_locations is not None
                and pkg not in items
            ):
                items.append(pkg)
    return items


def build_nuitka_args(
    root: Path,
    output_dir: Path,
    version_file: Path,
    extra_args: list[str],
    *,
    target_platform: str | None = None,
) -> list[str]:
    platform_name = sys.platform if target_platform is None else target_platform
    entry = root / "src" / "main.py"
    assets_src = root / "assets"
    registry_src = root / "src" / "models" / "registry.json"
    excluded_plugins = _excluded_qt_plugins(platform_name)

    args = [
        sys.executable,
        "-m",
        "nuitka",
        "--standalone",
        "--assume-yes-for-downloads",
        "--enable-plugin=pyside6",
        "--include-qt-plugins=platforms,imageformats,iconengines",
        f"--noinclude-qt-plugins={','.join(excluded_plugins)}",
        f"--include-data-dir={assets_src}=assets",
        f"--include-data-files={registry_src}=models/registry.json",
        f"--include-data-files={version_file}=constants/VERSION",
        f"--output-dir={output_dir}",
        f"--output-filename={_output_filename(platform_name)}",
        f"--jobs={_default_jobs()}",
    ]
    if platform_name == "win32":
        args.append("--windows-console-mode=disable")
        icon_path = assets_src / "icons" / "bakbak.ico"
        if icon_path.is_file():
            args.append(f"--windows-icon-from-ico={icon_path}")
    for pkg in PACKAGES:
        args.append(f"--include-package={pkg}")
    for pkg in _package_data_list(platform_name):
        args.append(f"--include-package-data={pkg}")
    for mod in EXCLUDED_IMPORTS:
        args.append(f"--nofollow-import-to={mod}")
    args.extend(extra_args)
    args.append(str(entry))
    return args


def main() -> int:
    parser = argparse.ArgumentParser(description="Build BakBak with Nuitka standalone.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("dist/nuitka"),
        help="Directory for Nuitka build outputs.",
    )
    ns, extra_args = parser.parse_known_args()
    root = Path(__file__).resolve().parents[1]
    output_dir = (
        ns.output_dir if ns.output_dir.is_absolute() else (root / ns.output_dir)
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    version_file = _write_version_file(root, output_dir)

    env = dict(os.environ)
    src_dir = str(root / "src")
    existing_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = (
        f"{src_dir}{os.pathsep}{existing_pp}" if existing_pp else src_dir
    )

    cmd = build_nuitka_args(root, output_dir, version_file, extra_args)
    return subprocess.run(cmd, cwd=root, env=env, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
