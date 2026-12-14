import importlib
import os
import sys
from pathlib import Path

from constants.version import get_version
from system.paths import assets_dir, registry_path

_NATIVE_MODULES = (
    "numpy",
    "scipy",
    "sounddevice",
    "soundfile",
    "ctranslate2",
    "faster_whisper",
    "onnxruntime",
    "onnx_asr",
    "sherpa_onnx",
    "llama_cpp",
    "av",
    "PySide6.QtCore",
    "PySide6.QtGui",
    "PySide6.QtWidgets",
    "PySide6.QtNetwork",
)

_APP_MODULES = (
    "app",
    "audio.speech_gate",
    "core.live_session",
    "core.pipeline",
    "core.roles",
    "models.backends",
    "models.clear",
    "models.detector",
    "models.download",
    "models.formatter",
    "models.hima_onnx",
    "models.registry",
    "ui.models",
    "ui.overlay",
    "ui.settings_window",
    "ui.theme",
)


def run_self_test() -> int:
    if (
        sys.platform.startswith("linux")
        and not os.environ.get("QT_QPA_PLATFORM")
        and not os.environ.get("DISPLAY")
        and not os.environ.get("WAYLAND_DISPLAY")
    ):
        os.environ["QT_QPA_PLATFORM"] = "offscreen"

    native_list: list[str] = list(_NATIVE_MODULES)
    if sys.platform.startswith("linux"):
        native_list.append("evdev")

    for mod in (*native_list, *_APP_MODULES):
        importlib.import_module(mod)

    logo = assets_dir() / "logo.png"
    icon64 = assets_dir() / "icons" / "logo-64.png"
    reg = registry_path()
    for asset in (logo, icon64, reg):
        if not asset.is_file() or asset.stat().st_size == 0:
            raise FileNotFoundError(f"Missing bundled asset: {asset}")
        asset.read_bytes()

    import faster_whisper
    from PySide6.QtWidgets import QApplication

    from audio.speech_gate import SileroFrameVAD
    from models.registry import load_registry

    vad_file = Path(faster_whisper.__file__).parent / "assets" / "silero_vad_v6.onnx"
    if not vad_file.is_file():
        raise FileNotFoundError(f"Missing Silero VAD asset: {vad_file}")
    SileroFrameVAD()

    entries = load_registry(reg)
    if not entries:
        raise RuntimeError("Registry loaded 0 entries")

    QApplication.instance() or QApplication([])
    print(f"bakbak {get_version()} self-test ok ({len(entries)} registry entries)")
    return 0
