HIDDEN_MODEL_IDS: frozenset[str] = frozenset(
    {
        "language-detector",
        "clear-studio",
        "clear-natural",
        "s1-mini",
    }
)

DEFAULT_EN_MODEL = "parakeet-unified-en-0.6b"
DEFAULT_IN_MODEL = "hima-asr-onnx-int8"

INDIC_CODES: frozenset[str] = frozenset(
    {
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
        "or",
    }
)

LANG_NAMES: dict[str, str] = {
    "en": "English",
    "hi": "Hindi",
    "bn": "Bengali",
    "as": "Assamese",
    "gu": "Gujarati",
    "kn": "Kannada",
    "ml": "Malayalam",
    "mr": "Marathi",
    "pa": "Punjabi",
    "ta": "Tamil",
    "te": "Telugu",
    "or": "Odia",
    "zh": "Chinese",
    "ja": "Japanese",
    "ko": "Korean",
    "es": "Spanish",
    "fr": "French",
    "de": "German",
    "ru": "Russian",
    "ar": "Arabic",
    "pt": "Portuguese",
    "it": "Italian",
}
