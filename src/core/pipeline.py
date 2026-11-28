import os
from collections.abc import Callable
from dataclasses import dataclass

from constants.config import (
    FORMATTER_MODEL,
    INDIC_LANGUAGE_MODEL,
    WISPER_MODEL_DETECTION,
    WISPER_MODEL_TRANSCRIPTION,
)
from models.clear import ClearEnhancer


@dataclass
class Result:
    language: str
    text: str


class Pipeline:
    def __init__(self, cleaner, detector, transcriber, formatter):
        self._cleaner = cleaner
        self._detector = detector
        self._transcriber = transcriber
        self._formatter = formatter

    def run(
        self,
        path: str,
        language: str | None = None,
        on_stage: Callable[[str], None] | None = None,
    ) -> Result:
        if on_stage is not None:
            on_stage("cleaning")
        clean_path = self._clean(path)
        try:
            if on_stage is not None:
                on_stage("transcribing")
            language = language or self._detector.detect(clean_path)
            text = self._transcriber.transcribe(clean_path, language)
        finally:
            if clean_path != path:
                os.remove(clean_path)
        if language == "en":
            if on_stage is not None:
                on_stage("formatting")
            text = self._formatter.format(text)
        return Result(language, text)

    def _clean(self, path: str) -> str:
        try:
            return self._cleaner.clean(path)
        except (OSError, RuntimeError, ValueError) as error:
            print(f"Clear failed, using original audio: {error}")
            return path


def build_pipeline() -> Pipeline:
    from models.detector import LanguageDetector
    from models.engines import HimaEngine, WhisperEngine
    from models.formatter import S1Formatter
    from models.lazy import OnDemand
    from models.transcriber import Transcriber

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
        OnDemand("clear", ClearEnhancer),  # new first stage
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
