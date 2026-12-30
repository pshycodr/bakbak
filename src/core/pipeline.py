import os
import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from constants.config import (
    FORMATTER_MODEL,
    WISPER_MODEL_DETECTION,
)
from constants.settings import settings
from core.keep_models import active_pipeline_slots, effective_kept_slots
from core.signature import append_signature
from models.catalog import (
    ModelNotInstalledError,
    get_model_specs,
    resolve_model_dir,
)
from models.transliterator import transliterate_text
from system.post_process import run_post_process

_ENGLISH_ONLY_PATTERN = re.compile(r"^[A-Za-z0-9\s.,!?'\"():;\-]+$")


def should_format_english(text: str) -> bool:
    stripped = text.strip()
    return bool(stripped) and _ENGLISH_ONLY_PATTERN.fullmatch(stripped) is not None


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
        self._syncing_keep = False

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

            if val.effective_english_engine == "hima" and language in ("en", None):
                text = self.transcriber.engine_for("hi").transcribe(
                    clean_path, language
                )
            else:
                text = self.transcriber.transcribe(clean_path, language)
        finally:
            if clean_path != path:
                os.remove(clean_path)

        if (
            language == "en"
            and settings.formatter_enabled
            and should_format_english(text)
        ):
            if on_stage is not None:
                on_stage("formatting")
            text = self.formatter.format(text)
        resolved_language = language or "auto"
        if settings.transliteration_enabled and resolved_language != "en":
            text = transliterate_text(text, resolved_language)
        text = run_post_process(text, language=resolved_language)
        # Append signature last so custom processors and transliteration never alter it.
        text = append_signature(text)
        return Result(resolved_language, text)

    def mark_cleaner_stale(self) -> None:
        if hasattr(self.cleaner, "mark_stale"):
            self.cleaner.mark_stale()

    def mark_whisper_stale(self) -> None:
        for handle in self._transcriber_handles():
            if hasattr(handle, "mark_stale"):
                handle.mark_stale()

    def mark_all_stale(self) -> None:
        for handle in (
            self.cleaner,
            self.detector,
            *self._transcriber_handles(),
            self.formatter,
        ):
            if hasattr(handle, "mark_stale"):
                handle.mark_stale()

    def sync_keep_models(self) -> None:
        """Apply Labs keep-loaded flags to active pipeline model handles.

        Resolves logical slots (``english``, ``indian``) dynamically through the
        transcriber so switching a role from Whisper to another model immediately
        unpins the old handle and pins the newly assigned model instead.
        """
        if self._syncing_keep:
            return
        self._syncing_keep = True
        try:
            snapshot = settings.snapshot()
            active = active_pipeline_slots(snapshot)
            kept = effective_kept_slots(
                enabled=settings.keep_models_enabled,
                selected_slots=settings.keep_models_slots,
                active_slots=active,
            )

            self._set_handle_keep(self.cleaner, "cleaner" in kept)
            self._set_handle_keep(self.detector, "detector" in kept)
            self._set_handle_keep(self.formatter, "formatter" in kept)

            kept_transcribers: set[int] = set()
            if "english" in kept:
                kept_transcribers.add(id(self.transcriber.engine_for("en")))
            if "indian" in kept:
                kept_transcribers.add(id(self.transcriber.engine_for("hi")))
            for handle in self._transcriber_handles():
                self._set_handle_keep(handle, id(handle) in kept_transcribers)
        finally:
            self._syncing_keep = False

    @staticmethod
    def _set_handle_keep(handle: Any, keep: bool) -> None:
        if hasattr(handle, "set_keep"):
            handle.set_keep(keep)

    def _transcriber_handles(self) -> list[Any]:
        if hasattr(self.transcriber, "all_handles"):
            return list(self.transcriber.all_handles())
        return [
            self.transcriber.engine_for("en"),
            self.transcriber.engine_for("hi"),
        ]

    def _clean(self, path: str) -> str:
        try:
            return self.cleaner.clean(path)
        except ModelNotInstalledError:
            raise
        except (OSError, RuntimeError, ValueError) as error:
            print(f"Clear failed, using original audio: {error}")
            return path


def build_pipeline() -> Pipeline:
    from core.roles import resolve_model_for_language
    from models.download.storage import resolve_model_dir as resolve_registry_dir
    from models.lazy import OnDemand
    from models.registry import load_registry
    from models.transcriber import Transcriber
    from schemas.models import RegistryEntry

    registry = load_registry()
    registry_by_id = {entry.id: entry for entry in registry}

    def _managed_dir(registry_id: str):
        entry = registry_by_id.get(registry_id)
        if entry is None:
            return None
        return resolve_registry_dir(settings.models_dir, entry)

    def _load_clear():
        from models.clear import ClearEnhancer

        return ClearEnhancer()

    def _load_detector():
        from models.detector import LanguageDetector

        return LanguageDetector(whisper("detector", WISPER_MODEL_DETECTION))

    def _load_formatter():
        from models.formatter import S1Formatter

        return S1Formatter()

    def whisper(spec_id: str, name: str):
        os.environ["HF_HUB_OFFLINE"] = "1"
        from faster_whisper import WhisperModel

        reg_id = f"whisper-{name}" if spec_id == "whisper" else "language-detector"
        resolved = _managed_dir(reg_id)
        if resolved is None:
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
        os.environ["HF_HUB_OFFLINE"] = "1"
        from models.engines import HimaEngine
        from models.hima_onnx import HimaONNX

        resolved = _managed_dir("hima-asr-onnx-int8")
        if resolved is None:
            spec = get_model_specs()["hima"]
            resolved = resolve_model_dir(settings.models_dir, spec)
        if resolved is None:
            raise ModelNotInstalledError("Model not installed. Open settings.")
        return HimaEngine(
            HimaONNX(str(resolved), precision="int8", threads=4),
            style="mixed",
        )

    def _entry_dir(entry: RegistryEntry):
        found = resolve_registry_dir(settings.models_dir, entry)
        if found is not None:
            return found
        if entry.id.startswith("whisper-"):
            suffix = entry.id.removeprefix("whisper-")
            spec = get_model_specs(whisper_model=suffix).get("whisper")
            if spec is not None:
                return resolve_model_dir(settings.models_dir, spec)
        if entry.id == "hima-asr-onnx-int8":
            return resolve_model_dir(settings.models_dir, get_model_specs()["hima"])
        return None

    def _is_entry_installed(entry: RegistryEntry) -> bool:
        return _entry_dir(entry) is not None

    def _load_entry(entry: RegistryEntry):
        os.environ["HF_HUB_OFFLINE"] = "1"
        if entry.id == "hima-asr-onnx-int8":
            return hima()
        if entry.id.startswith("whisper-"):
            from models.engines import WhisperEngine

            suffix = entry.id.removeprefix("whisper-")
            return WhisperEngine(whisper("whisper", suffix))
        model_dir = _entry_dir(entry)
        if model_dir is None:
            raise ModelNotInstalledError("Model not installed. Open settings.")
        from models.backends import create_backend

        runner = create_backend(entry)
        runner.load(model_dir, settings)
        return runner

    def _load_default_whisper():
        from models.engines import WhisperEngine

        return WhisperEngine(whisper("whisper", settings.whisper_model))

    handles: dict[str, OnDemand] = {
        "whisper": OnDemand("whisper", _load_default_whisper),
        "hima": OnDemand("hima", hima),
    }

    def _role_engine(language: str) -> OnDemand:
        entry = resolve_model_for_language(
            language, settings.roles, registry, _is_entry_installed
        )
        handle = handles.get(entry.id)
        if handle is None:
            handle = OnDemand(entry.id, lambda e=entry: _load_entry(e))
            handles[entry.id] = handle
            # Sync keep state immediately so a newly selected role stays loaded
            # on its very first run after switching models in Settings.
            pipeline.sync_keep_models()
        return handle

    pipeline = Pipeline(
        OnDemand("clear", _load_clear),
        OnDemand("detector", _load_detector),
        Transcriber(
            {"en": handles["whisper"]},
            fallback=handles["hima"],
            role_engine_fn=_role_engine,
            all_handles_fn=lambda: list(handles.values()),
        ),
        OnDemand(FORMATTER_MODEL, _load_formatter),
    )
    pipeline.sync_keep_models()
    return pipeline
