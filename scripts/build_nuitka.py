import argparse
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

EXCLUDED_IMPORTS = (
    "torch",
    "transformers",
    "PySide6.QtPdf",
    "PySide6.QtPrintSupport",
    "PySide6.QtWebEngineCore",
    "PySide6.QtWebEngineWidgets",
)

EXCLUDED_QT_PLUGINS = (
    "printsupport",
    "egldeviceintegrations",
    "qpdf",
    "qeglfs",
    "qlinuxfb",
    "qminimalegl",
    "qvkkhrdisplay",
    "qvnc",
)


def _write_version_file(root: Path, output_dir: Path) -> Path:
    data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    version = str(data["project"]["version"])
    version_file = output_dir / "VERSION"
    version_file.write_text(f"{version}\n", encoding="utf-8")
    return version_file


def _default_jobs() -> int:
    cpu_count = os.cpu_count() or 4
    if os.environ.get("CI") or os.environ.get("GITHUB_ACTIONS"):
        return cpu_count
    return min(4, cpu_count)


def build_nuitka_args(
    root: Path,
    output_dir: Path,
    version_file: Path,
    extra_args: list[str],
) -> list[str]:
    entry = root / "src" / "main.py"
    assets_src = root / "assets"
    registry_src = root / "src" / "models" / "registry.json"
    args = [
        sys.executable,
        "-m",
        "nuitka",
        "--standalone",
        "--assume-yes-for-downloads",
        "--enable-plugin=pyside6",
        "--include-qt-plugins=platforms,imageformats,iconengines",
        f"--noinclude-qt-plugins={','.join(EXCLUDED_QT_PLUGINS)}",
        f"--include-data-dir={assets_src}=assets",
        f"--include-data-files={registry_src}=models/registry.json",
        f"--include-data-files={version_file}=constants/VERSION",
        f"--output-dir={output_dir}",
        "--output-filename=bakbak",
        f"--jobs={_default_jobs()}",
    ]
    for pkg in PACKAGES:
        args.append(f"--include-package={pkg}")
    for pkg in PACKAGE_DATA:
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
