import os

WISPER_MODEL_TRANSCRIPTION = "small.en"
WISPER_MODEL_DETECTION = "base"
WHISPER_ENGLISH_MODELS = ("base.en", "small.en", "medium.en")

INDIC_ONNX_REPO = "Prahaladha/hima-asr-ONNX"
INDIC_ONNX_REV = "18fa854f8ecaf2f48fe7416035643f86da3834d8"

FORMATTER_MODEL = "s1-mini"
ENABLE_FORMATTER = True
S1_STYLING = "auto"
S1_STRUCTURE = "auto"
S1_CONTEXT = "auto"
S1_DEFAULT_STYLING = "semi-formal"

CLEAR_REPO = "desert-ant-labs/clear"
CLEAR_FILE = "clear-studio.onnx"
CLEAR_FILES = ("clear-studio.onnx", "clear-natural.onnx")

BUBBLE_WIDTH = 232
BUBBLE_TRANSCRIPT_WIDTH = 420
BUBBLE_TRANSCRIPT_MAX_HEIGHT = 200
BUBBLE_HEIGHT = 52
BUBBLE_BOTTOM_MARGIN = 64
SHOW_LIVE_TRANSCRIPT = True

RECORD_SAMPLE_RATE = 48_000
RECORD_BLOCK_SIZE = 512
MIN_RECORD_SECONDS = 0.4
DETECT_SECONDS = 5.0
MIN_SPEECH_SECONDS = 1.0
MIN_DETECT_CONFIDENCE = 0.7
LIVE_CHUNK_SECONDS = 1.0
MAX_CHUNK_SECONDS = 15.0
VAD_MIN_SILENCE_MS = 500
INPUT_DEVICE: str | None = None

SUPPORTED_LANGUAGES = (
    "en",
    "hi",
    "bn",
    "as",
    "gu",
    "kn",
    "ml",
    "mr",
    "pa",
    "ta",
    "te",
)
DEFAULT_ENABLED_LANGUAGES = ("en", "hi", "bn")
FALLBACK_LANGUAGE = "en"

ENABLED_LANGUAGES = frozenset(
    lang.strip()
    for lang in os.environ.get(
        "BAKBAK_LANGUAGES", ",".join(DEFAULT_ENABLED_LANGUAGES)
    ).split(",")
    if lang.strip()
)

AUTO_PASTE = True
PASTE_MODIFIERS = ("ctrl",)
START_AT_LOGIN = False

HOTKEY = os.environ.get("BAKBAK_HOTKEY", "ctrl+alt+space")
SETTINGS_HOTKEY = os.environ.get("BAKBAK_SETTINGS_HOTKEY", "ctrl+alt+s")
