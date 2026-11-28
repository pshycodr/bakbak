import os

WISPER_MODEL_TRANSCRIPTION = "small.en"
WISPER_MODEL_DETECTION = "base"

INDIC_LANGUAGE_MODEL = "Prahaladha/hima-asr"


# SuperWhisper/S1-mini
FORMATTER_MODEL = "s1-mini"
S1_STYLING = "auto"
S1_STRUCTURE = "auto"
S1_CONTEXT = "auto"
S1_DEFAULT_STYLING = "semi-formal"

CLEAR_REPO = "desert-ant-labs/clear"
CLEAR_FILE = "clear-studio.onnx"  # or "clear-natural.onnx" to keep room tone

BUBBLE_WIDTH = 232
BUBBLE_LIVE_WIDTH = 380
BUBBLE_HEIGHT = 52
BUBBLE_BOTTOM_MARGIN = 64

RECORD_SAMPLE_RATE = 48_000
RECORD_BLOCK_SIZE = 512
MIN_RECORD_SECONDS = 0.4
DETECT_SECONDS = 5.0
LIVE_CHUNK_SECONDS = 2.0

AUTO_PASTE = True
PASTE_MODIFIERS = ("ctrl",)

HOTKEY = os.environ.get("BAKBAK_HOTKEY", "ctrl+alt+space")
