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
    "huggingface_hub",
    "onnxruntime",
    "onnx_asr",
    "sherpa_onnx",
    "llama_cpp",
    "av",
    "libdf",
    "PySide6.QtCore",
    "PySide6.QtGui",
    "PySide6.QtWidgets",
    "PySide6.QtNetwork",
    "PySide6.QtSvg",
)


APP_MODULES = (
    "app",
    "audio.recorder",
    "audio.speech_gate",
    "audio.vad",
    "bakbak",
    "constants.config",
    "constants.languages",
    "constants.settings",
    "constants.validation",
    "constants.version",
    "core.keep_models",
    "core.live_session",
    "core.pipeline",
    "core.roles",
    "core.signature",
    "main",
    "models.auto_style",
    "models.backends",
    "models.backends.base",
    "models.backends.hima_backend",
    "models.backends.onnx_asr_backend",
    "models.backends.sherpa_backend",
    "models.backends.whisper_backend",
    "models.catalog",
    "models.clear",
    "models.detector",
    "models.download",
    "models.download.compat",
    "models.download.manager",
    "models.download.storage",
    "models.download.transfer",
    "models.download.verifier",
    "models.engines",
    "models.formatter",
    "models.hima_onnx",
    "models.lazy",
    "models.registry",
    "models.transcriber",
    "models.transliterator",
    "schemas",
    "schemas.hardware",
    "schemas.models",
    "system.autostart",
    "system.autostart_win32",
    "system.hardware",
    "system.hardware_win32",
    "system.hotkey",
    "system.hotkey_state",
    "system.hotkey_win32",
    "system.hotkey_win32_keys",
    "system.output",
    "system.output_win32",
    "system.paths",
    "system.portaudio",
    "system.post_process",
    "system.self_test",
    "system.single_instance",
    "system.update_checker",
    "ui.about_page",
    "ui.general_page",
    "ui.labs",
    "ui.labs.collapsible",
    "ui.labs.confirm_cancel_row",
    "ui.labs.custom_processor_row",
    "ui.labs.form_row",
    "ui.labs.icon_tile",
    "ui.labs.keep_models_row",
    "ui.labs.page",
    "ui.labs.segmented_control",
    "ui.labs.signature_row",
    "ui.labs.transliteration_row",
    "ui.languages_page",
    "ui.model_cards",
    "ui.models",
    "ui.models.details_drawer",
    "ui.models.helpers",
    "ui.models.page",
    "ui.models.progress_ring",
    "ui.models.role_cards",
    "ui.models.row_widget",
    "ui.models.toast",
    "ui.overlay",
    "ui.pill",
    "ui.pill.audio_level",
    "ui.pill.clock",
    "ui.pill.constants",
    "ui.pill.context",
    "ui.pill.controller",
    "ui.pill.draw",
    "ui.pill.draw.background",
    "ui.pill.draw.bars",
    "ui.pill.draw.eyes",
    "ui.pill.draw.keycap",
    "ui.pill.draw.label",
    "ui.pill.draw.mascot",
    "ui.pill.draw.shadow",
    "ui.pill.draw.shapes",
    "ui.pill.draw.sparks",
    "ui.pill.draw.voice_bars",
    "ui.pill.easing",
    "ui.onboarding",
    "ui.onboarding.constants",
    "ui.onboarding.constants.game",
    "ui.onboarding.constants.languages",
    "ui.onboarding.constants.models_page",
    "ui.onboarding.constants.tokens",
    "ui.onboarding.download",
    "ui.onboarding.download_full",
    "ui.onboarding.download_mini",
    "ui.onboarding.download_overlays",
    "ui.onboarding.languages",
    "ui.onboarding.models_drawer",
    "ui.onboarding.models_modals",
    "ui.onboarding.models_page",
    "ui.onboarding.models_role_cards",
    "ui.onboarding.models_row",
    "ui.onboarding.progress",
    "ui.onboarding.runner_logic",
    "ui.onboarding.runner_view",
    "ui.onboarding.types",
    "ui.onboarding.types.models",
    "ui.onboarding.utils",
    "ui.onboarding.utils.folder_picker",
    "ui.onboarding.utils.fonts",
    "ui.onboarding.utils.formatting",
    "ui.onboarding.utils.model_helpers",
    "ui.onboarding.welcome",
    "ui.onboarding.widgets",
    "ui.onboarding.widgets.chunky_button",
    "ui.onboarding.widgets.language_card",
    "ui.onboarding.widgets.mascot",
    "ui.onboarding.widgets.model_rows",
    "ui.onboarding.widgets.overall_bar",
    "ui.onboarding.widgets.pill_ring",
    "ui.onboarding.widgets.rotating_word",
    "ui.onboarding.wizard",
    "ui.pill.handsfree",
    "ui.pill.handsfree.armed_hint",
    "ui.pill.handsfree.cancel_shake",
    "ui.pill.handsfree.constants",
    "ui.pill.handsfree.frame",
    "ui.pill.handsfree.label_swap",
    "ui.pill.handsfree.lift_off",
    "ui.pill.layout",
    "ui.pill.states",
    "ui.pill.states.base",
    "ui.pill.states.cancelled",
    "ui.pill.states.cleaning",
    "ui.pill.states.done",
    "ui.pill.states.error",
    "ui.pill.states.formatting",
    "ui.update_banner",
    "ui.pill.states.invocation",
    "ui.pill.states.listening",
    "ui.pill.states.loading",
    "ui.pill.states.no_speech",
    "ui.pill.states.transcribing",
    "ui.pill.theme",
    "ui.pill.transition",
    "ui.pill.typewriter",
    "ui.pill.widget",
    "ui.pipeline_page",
    "ui.settings_window",
    "ui.setup_wizard",
    "ui.stepper",
    "ui.theme",
    "ui.widgets",
)


def run_self_test() -> int:
    if (
        sys.platform.startswith("linux")
        and not os.environ.get("QT_QPA_PLATFORM")
        and not os.environ.get("DISPLAY")
        and not os.environ.get("WAYLAND_DISPLAY")
    ):
        os.environ["QT_QPA_PLATFORM"] = "offscreen"

    from system.portaudio import (
        bundled_portaudio_path,
        load_sounddevice,
        mapped_portaudio_paths,
    )

    load_sounddevice()

    native_list: list[str] = list(_NATIVE_MODULES)
    if sys.platform.startswith("linux"):
        native_list.append("evdev")

    for mod in (*native_list, *APP_MODULES):
        importlib.import_module(mod)

    loaded_portaudio = mapped_portaudio_paths()
    if sys.platform.startswith("linux"):
        if not loaded_portaudio:
            raise RuntimeError("PortAudio library is not loaded")
        bundled = bundled_portaudio_path()
        if bundled is not None:
            loaded_paths = {str(Path(path).resolve()) for path in loaded_portaudio}
            if str(bundled.resolve()) not in loaded_paths:
                raise RuntimeError(
                    f"Bundled PortAudio {bundled} is not loaded: {loaded_portaudio}"
                )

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
    if loaded_portaudio:
        print(f"portaudio: {loaded_portaudio[0]}")
    print(f"bakbak {get_version()} self-test ok ({len(entries)} registry entries)")
    return 0
