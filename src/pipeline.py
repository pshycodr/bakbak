from dataclasses import dataclass

from constants.config import (
    FORMATTER_MODEL,
    INDIC_LANGUAGE_MODEL,
    WISPER_MODEL_DETECTION,
    WISPER_MODEL_TRANSCRIPTION,
)


@dataclass
class Result:
    language: str
    text: str


class Pipeline:
    def __init__(self, detector, transcriber, formatter):
        self._detector = detector
        self._transcriber = transcriber
        self._formatter = formatter

    def run(self, path: str, language: str | None = None) -> Result:
        language = language or self._detector.detect(path)  # or manual override
        text = self._transcriber.transcribe(path, language)
        if language == "en":
            text = self._formatter.format(text)
        return Result(language, text)


def build_pipeline() -> Pipeline:
    from detector import LanguageDetector
    from engines import HimaEngine, WhisperEngine
    from formatter import S1Formatter
    from lazy import OnDemand
    from transcriber import Transcriber

    def whisper(name):
        from faster_whisper import WhisperModel

        return WhisperModel(name, device="cpu", compute_type="int8", cpu_threads=8)

    def hima():
        import torch
        from transformers import AutoModel

        model = AutoModel.from_pretrained(
            INDIC_LANGUAGE_MODEL, trust_remote_code=True, dtype=torch.float32
        ).eval()
        return HimaEngine(model)

    return Pipeline(
        OnDemand("detector", lambda: LanguageDetector(whisper(WISPER_MODEL_DETECTION))),
        Transcriber(
            {
                "en": OnDemand(
                    WISPER_MODEL_TRANSCRIPTION,
                    lambda: WhisperEngine(whisper(WISPER_MODEL_TRANSCRIPTION)),
                )
            },
            fallback=OnDemand("hima", hima),
        ),
        OnDemand(FORMATTER_MODEL, S1Formatter),
    )
