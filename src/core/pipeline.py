import os
from collections.abc import Callable
from dataclasses import dataclass

from constants.config import (
    FORMATTER_MODEL,
    INDIC_LANGUAGE_MODEL,
    WISPER_MODEL_DETECTION,
)
from constants.settings import settings
from models.clear import ClearEnhancer


@dataclass
class Result:
    language: str
    text: str


class Pipeline:
    def __init__(self, cleaner, detector, transcriber, formatter):
        self.cleaner = cleaner
        self.detector = detector
        self.transcriber = transcriber
        self.formatter = formatter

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
            language = language or self.detector.detect(clean_path)
            text = self.transcriber.transcribe(clean_path, language)
        finally:
            if clean_path != path:
                os.remove(clean_path)
        if language == "en" and settings.enable_formatter:
            if on_stage is not None:
                on_stage("formatting")
            text = self.formatter.format(text)
        return Result(language, text)

    def mark_cleaner_stale(self) -> None:
        if hasattr(self.cleaner, "mark_stale"):
            self.cleaner.mark_stale()

    def mark_whisper_stale(self) -> None:
        engine = self.transcriber.engine_for("en")
        if hasattr(engine, "mark_stale"):
            engine.mark_stale()

    def _clean(self, path: str) -> str:
        try:
            return self.cleaner.clean(path)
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

        try:
            return WhisperModel(
                name,
                device="cpu",
                compute_type="int8",
                cpu_threads=8,
                local_files_only=True,
            )
        except (OSError, RuntimeError):
            return WhisperModel(name, device="cpu", compute_type="int8", cpu_threads=8)

    def _load_hima_from(model_dir: str):
        import torch
        from transformers import AutoModel

        # Process-global setting; Hima ASR is the only PyTorch model in this process.
        torch.set_num_threads(4)
        model = AutoModel.from_pretrained(
            model_dir,
            trust_remote_code=True,
            dtype=torch.float32,
            local_files_only=True,
            low_cpu_mem_usage=True,
        ).eval()
        if hasattr(model, "_get_helpers"):
            model._get_helpers()
        return HimaEngine(model)

    def hima():
        from huggingface_hub import snapshot_download

        try:
            model_dir = snapshot_download(INDIC_LANGUAGE_MODEL, local_files_only=True)
            return _load_hima_from(model_dir)
        except OSError:
            model_dir = snapshot_download(INDIC_LANGUAGE_MODEL)
            return _load_hima_from(model_dir)

    return Pipeline(
        OnDemand("clear", ClearEnhancer),
        OnDemand("detector", lambda: LanguageDetector(whisper(WISPER_MODEL_DETECTION))),
        Transcriber(
            {
                "en": OnDemand(
                    "whisper",
                    lambda: WhisperEngine(whisper(settings.whisper_model)),
                )
            },
            fallback=OnDemand("hima", hima),
        ),
        OnDemand(FORMATTER_MODEL, S1Formatter),
    )
