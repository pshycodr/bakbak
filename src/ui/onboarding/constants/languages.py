from ui.onboarding.types.models import LanguageOption, ModelDisplayInfo

# Strings copied verbatim from prototype src/index.html; te, kn, ml contain U+200C ZWNJ.
LANGUAGE_OPTIONS: tuple[LanguageOption, ...] = (
    LanguageOption("en", "English", "BakBak", "English", "latin"),
    LanguageOption("hi", "हिन्दी", "बकबक", "Hindi", "devanagari"),
    LanguageOption("bn", "বাংলা", "বকবক", "Bengali", "bangla"),
    LanguageOption("ta", "தமிழ்", "பக்பக்", "Tamil", "tamil"),
    LanguageOption("te", "తెలుగు", "బక్\u200cబక్", "Telugu", "telugu"),
    LanguageOption("mr", "मराठी", "बकबक", "Marathi", "devanagari"),
    LanguageOption("gu", "ગુજરાતી", "બકબક", "Gujarati", "gujarati"),
    LanguageOption("kn", "ಕನ್ನಡ", "ಬಕ್\u200cಬಕ್", "Kannada", "kannada"),
    LanguageOption("ml", "മലയാളം", "ബക്\u200cബക്", "Malayalam", "malayalam"),
    LanguageOption("pa", "ਪੰਜਾਬੀ", "ਬਕਬਕ", "Punjabi", "gurmukhi"),
    LanguageOption("as", "অসমীয়া", "বকবক", "Assamese", "bangla"),
)

DEFAULT_LANGUAGE_CODES: tuple[str, ...] = ("en", "hi", "bn")

MODEL_DISPLAY: tuple[ModelDisplayInfo, ...] = (
    ModelDisplayInfo("hima", "hima-asr-onnx-int8", "Hima ASR", "Indian languages"),
    ModelDisplayInfo(
        "detector",
        "language-detector",
        "Language detector",
        "Knows which language you spoke",
    ),
    ModelDisplayInfo(
        "clear", "clear-studio", "Noise cleanup", "Removes background noise"
    ),
    ModelDisplayInfo(
        "whisper", "whisper-small.en", "Whisper small.en", "English speech"
    ),
    ModelDisplayInfo("s1-mini", "s1-mini", "S1-mini formatter", "English punctuation"),
)

MODEL_DISPLAY_BY_SHORT_ID: dict[str, ModelDisplayInfo] = {
    item.short_id: item for item in MODEL_DISPLAY
}

MODEL_ID_TO_REGISTRY: dict[str, str] = {
    item.short_id: item.registry_id for item in MODEL_DISPLAY
}

REGISTRY_TO_SHORT_ID: dict[str, str] = {
    item.registry_id: item.short_id for item in MODEL_DISPLAY
}
