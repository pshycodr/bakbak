import os
from collections.abc import Callable
from dataclasses import dataclass

from constants.config import (
    FORMATTER_MODEL,
    INDIC_ONNX_REPO,
    INDIC_ONNX_REV,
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
                cpu_threads=4,
                local_files_only=True,
            )
        except (OSError, RuntimeError):
            return WhisperModel(name, device="cpu", compute_type="int8", cpu_threads=4)

    def hima():
        import shutil
        from pathlib import Path

        from huggingface_hub import constants, snapshot_download

        from models.hima_onnx import HimaONNX

        local_dir = (
            Path(os.environ.get("HF_HOME", constants.HF_HOME))
            / "local"
            / INDIC_ONNX_REPO.replace("/", "--")
        )
        if not (local_dir / "onnx" / "encoder_model_int8.onnx").exists():
            allow = [
                "*.npy",
                "*.json",
                "onnx/*_int8.onnx*",
            ]
            try:
                snap = Path(
                    snapshot_download(
                        INDIC_ONNX_REPO,
                        revision=INDIC_ONNX_REV,
                        allow_patterns=allow,
                        local_files_only=True,
                    )
                )
            except OSError:
                snap = Path(
                    snapshot_download(
                        INDIC_ONNX_REPO,
                        revision=INDIC_ONNX_REV,
                        allow_patterns=allow,
                    )
                )
            local_dir.mkdir(parents=True, exist_ok=True)
            (local_dir / "onnx").mkdir(exist_ok=True)
            for p in snap.iterdir():
                if p.is_file() and p.suffix in (".npy", ".json"):
                    shutil.copy2(p.resolve(), local_dir / p.name)
            for p in (snap / "onnx").glob("*_int8.onnx*"):
                shutil.copy2(p.resolve(), local_dir / "onnx" / p.name)

        return HimaEngine(
            HimaONNX(str(local_dir), precision="int8", threads=4),
            style="mixed",
        )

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
