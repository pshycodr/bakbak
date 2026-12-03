import os
from collections.abc import Callable
from dataclasses import dataclass

from constants.config import (
    FORMATTER_MODEL,
    WISPER_MODEL_DETECTION,
)
from constants.settings import settings
from models.catalog import (
    ModelNotInstalledError,
    get_model_specs,
    resolve_model_dir,
)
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
        val = settings.validation()
        if not val.valid:
            raise ModelNotInstalledError(val.errors[0])

        if val.cleaner_required:
            if on_stage is not None:
                on_stage("cleaning")
            clean_path = self._clean(path)
        else:
            clean_path = path

        try:
            if on_stage is not None:
                on_stage("transcribing")
            if language is None:
                if val.detector_required:
                    language = self.detector.detect(clean_path)
                elif val.effective_english_engine == "whisper":
                    language = "en"
                else:
                    enabled = settings.enabled_languages_list
                    language = enabled[0] if len(enabled) == 1 else None

            if language == "en" and val.effective_english_engine == "hima":
                text = self.transcriber.engine_for("hi").transcribe(clean_path, "en")
            else:
                text = self.transcriber.transcribe(clean_path, language)
        finally:
            if clean_path != path:
                os.remove(clean_path)

        if language == "en" and val.formatter_required:
            if on_stage is not None:
                on_stage("formatting")
            text = self.formatter.format(text)
        return Result(language or "auto", text)

    def mark_cleaner_stale(self) -> None:
        if hasattr(self.cleaner, "mark_stale"):
            self.cleaner.mark_stale()

    def mark_whisper_stale(self) -> None:
        engine = self.transcriber.engine_for("en")
        if hasattr(engine, "mark_stale"):
            engine.mark_stale()

    def mark_all_stale(self) -> None:
        for handle in (
            self.cleaner,
            self.detector,
            self.transcriber.engine_for("en"),
            self.transcriber.engine_for("hi"),
            self.formatter,
        ):
            if hasattr(handle, "mark_stale"):
                handle.mark_stale()

    def _clean(self, path: str) -> str:
        try:
            return self.cleaner.clean(path)
        except ModelNotInstalledError:
            raise
        except (OSError, RuntimeError, ValueError) as error:
            print(f"Clear failed, using original audio: {error}")
            return path


def build_pipeline() -> Pipeline:
    from models.detector import LanguageDetector
    from models.engines import HimaEngine, WhisperEngine
    from models.formatter import S1Formatter
    from models.lazy import OnDemand
    from models.transcriber import Transcriber

    def whisper(spec_id: str, name: str):
        from faster_whisper import WhisperModel

        spec = get_model_specs(whisper_model=name)[spec_id]
        resolved = resolve_model_dir(settings.models_dir, spec)
        if resolved is not None:
            return WhisperModel(
                str(resolved),
                device="cpu",
                compute_type="int8",
                cpu_threads=4,
                local_files_only=True,
            )
        try:
            return WhisperModel(
                name,
                device="cpu",
                compute_type="int8",
                cpu_threads=4,
                local_files_only=True,
            )
        except (OSError, RuntimeError) as exc:
            raise ModelNotInstalledError("Model not installed. Open settings.") from exc

    def hima():
        from models.hima_onnx import HimaONNX

        spec = get_model_specs()["hima"]
        resolved = resolve_model_dir(settings.models_dir, spec)
        if resolved is None:
            raise ModelNotInstalledError("Model not installed. Open settings.")
        return HimaEngine(
            HimaONNX(str(resolved), precision="int8", threads=4),
            style="mixed",
        )

    return Pipeline(
        OnDemand("clear", ClearEnhancer),
        OnDemand(
            "detector",
            lambda: LanguageDetector(whisper("detector", WISPER_MODEL_DETECTION)),
        ),
        Transcriber(
            {
                "en": OnDemand(
                    "whisper",
                    lambda: WhisperEngine(whisper("whisper", settings.whisper_model)),
                )
            },
            fallback=OnDemand("hima", hima),
        ),
        OnDemand(FORMATTER_MODEL, S1Formatter),
    )
