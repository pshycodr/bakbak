from dataclasses import dataclass

from constants.config import (
    INDIC_LANGUAGE_MODEL,
    WISPER_MODEL_DETECTION,
    WISPER_MODEL_TRANSCRIPTION,
)


@dataclass
class Result:
    language: str
    text: str


class Pipeline:
    def __init__(self, detector, transcriber):
        self._detector = detector
        self._transcriber = transcriber

    def run(self, path: str, language: str | None = None) -> Result:
        language = language or self._detector.detect(path)
        text = self._transcriber.transcribe(path, language)
        return Result(language, text)


def build_pipeline() -> Pipeline:
    import torch
    from faster_whisper import WhisperModel
    from transformers import AutoModel

    from detector import LanguageDetector
    from engines import HimaEngine, WhisperEngine
    from transcriber import Transcriber

    def whisper(name):
        return WhisperModel(name, device="cpu", compute_type="int8")

    hima = AutoModel.from_pretrained(
        INDIC_LANGUAGE_MODEL, trust_remote_code=True, dtype=torch.float32
    ).eval()

    return Pipeline(
        LanguageDetector(whisper(WISPER_MODEL_DETECTION)),
        Transcriber(
            {"en": WhisperEngine(whisper(WISPER_MODEL_TRANSCRIPTION))},
            fallback=HimaEngine(hima),
        ),
    )
