import logging
import math
import threading
import time
from collections.abc import Callable

import numpy as np
from PySide6.QtCore import QThread, Signal
from scipy.signal import resample_poly

from audio.recorder import Recorder
from audio.speech_gate import SpeechGate, choose_language
from audio.vad import find_pause_split, split_chunks_16k, trim_speech_16k
from constants.config import (
    LIVE_CHUNK_SECONDS,
    MAX_CHUNK_SECONDS,
    MIN_SPEECH_SECONDS,
    VAD_MIN_SILENCE_MS,
)
from constants.settings import settings
from core.pipeline import Pipeline, should_format_english
from core.signature import append_signature
from models.catalog import ModelNotInstalledError
from models.lazy import release_memory
from models.transliterator import transliterate_text
from system import output
from system.post_process import run_post_process

LOGGER = logging.getLogger(__name__)


def _to_16k(audio: np.ndarray, sample_rate: int) -> np.ndarray:
    if sample_rate == 16_000 or audio.size == 0:
        return audio.astype(np.float32, copy=False)
    divisor = math.gcd(16_000, sample_rate)
    return resample_poly(audio, 16_000 // divisor, sample_rate // divisor).astype(
        np.float32
    )


class LiveSession(QThread):
    """Runs speech-gated language detection, live chunk transcription, and finalization."""

    language_locked = Signal(str)
    partial_transcript = Signal(str)
    stage = Signal(str)
    finished_result = Signal(str, str, bool)
    too_short = Signal()
    failed = Signal(str)

    def __init__(
        self,
        pipeline: Pipeline,
        recorder: Recorder,
        fallback: str = "en",
        vad: Callable[[np.ndarray], float] | None = None,
    ) -> None:
        super().__init__()
        self._pipeline = pipeline
        self._recorder = recorder
        self._fallback = fallback
        self._vad = vad
        self._stop_event = threading.Event()
        self._cancelled = False

    def request_stop(self) -> None:
        self._stop_event.set()

    def cancel(self) -> None:
        self._cancelled = True
        self._stop_event.set()

    def run(self) -> None:
        val = settings.validation()
        if not val.valid:
            self.failed.emit(val.errors[0])
            return

        language: str | None = None
        cleaner = None
        engine_handle = None
        engine = None
        sample_rate = self._recorder.sample_rate
        gate = SpeechGate(self._vad)
        vad_cursor = 0
        cursor = 0
        open_16k = np.empty(0, dtype=np.float32)
        committed_parts: list[str] = []
        last_live_at = 0.0

        def _pick_single_engine_lang(released: bool) -> str | None:
            if gate.voiced == 0:
                return None
            if not released and gate.seconds < MIN_SPEECH_SECONDS:
                return None
            if val.effective_english_engine == "whisper":
                return "en"
            enabled = settings.enabled_languages_list
            return enabled[0] if len(enabled) == 1 else "auto"

        def _engine_for(lang: str):
            if lang == "en" and val.effective_english_engine == "hima":
                return self._pipeline.transcriber.engine_for("hi")
            return self._pipeline.transcriber.engine_for(lang)

        try:
            while not self._stop_event.is_set() and language is None:
                raw_chunk, next_vad = self._recorder.read_since(vad_cursor)
                if raw_chunk.size > 0:
                    vad_cursor = next_vad
                    gate.push(_to_16k(raw_chunk, sample_rate))
                    if val.detector_required:
                        lang, confident = choose_language(
                            gate,
                            self._detect_probs,
                            settings.enabled_languages,
                            self._fallback,
                            released=False,
                        )
                    else:
                        lang = _pick_single_engine_lang(released=False)
                        confident = False
                    if lang is not None:
                        language = lang
                        if confident:
                            self.language_locked.emit(language)
                        cleaner = (
                            self._pipeline.cleaner.acquire()
                            if val.cleaner_required
                            else None
                        )
                        engine_handle = _engine_for(language)
                        engine = engine_handle.acquire()
                        break
                time.sleep(0.05)

            if self._cancelled:
                self._recorder.stop_array()
                return

            while not self._stop_event.is_set():
                new_raw, next_cursor = self._recorder.read_since(cursor)
                if new_raw.size > 0:
                    cursor = next_cursor
                    new_16k = self._clean_audio(cleaner, new_raw, sample_rate)
                    if new_16k.size > 0:
                        open_16k = (
                            new_16k
                            if open_16k.size == 0
                            else np.concatenate([open_16k, new_16k])
                        )

                assert engine is not None and language is not None
                split_at = find_pause_split(
                    open_16k, MAX_CHUNK_SECONDS, VAD_MIN_SILENCE_MS
                )
                if split_at is not None:
                    closed_chunk = open_16k[:split_at]
                    open_16k = open_16k[split_at:]
                    voiced = self._voiced(closed_chunk)
                    text = (
                        engine.transcribe_array(voiced, language)
                        if voiced.size > 0
                        else ""
                    )
                    if self._cancelled:
                        break
                    if text:
                        committed_parts.append(text)
                        if settings.show_live_transcript:
                            self.partial_transcript.emit(" ".join(committed_parts))
                    last_live_at = time.monotonic()
                    continue

                live_ok = getattr(engine, "live_preview", True)
                now = time.monotonic()
                if (
                    live_ok
                    and open_16k.size >= 8_000
                    and now - last_live_at >= LIVE_CHUNK_SECONDS
                ):
                    voiced = self._voiced(open_16k)
                    provisional = (
                        engine.transcribe_array(voiced, language, temperature=0.0)
                        if voiced.size > 0
                        else ""
                    )
                    if self._cancelled:
                        break
                    if settings.show_live_transcript:
                        display = (
                            [*committed_parts, provisional]
                            if provisional
                            else committed_parts
                        )
                        self.partial_transcript.emit(" ".join(display))
                    last_live_at = now
                else:
                    time.sleep(0.1)

            if language is None:
                tail_vad, _ = self._recorder.read_since(vad_cursor)
                if tail_vad.size > 0:
                    gate.push(_to_16k(tail_vad, sample_rate))
                full_raw = self._recorder.stop_array()
                if self._cancelled:
                    return

                if val.detector_required:
                    lang, confident = choose_language(
                        gate,
                        self._detect_probs,
                        settings.enabled_languages,
                        self._fallback,
                        released=True,
                    )
                else:
                    lang = _pick_single_engine_lang(released=True)
                    confident = False
                if self._cancelled or lang is None:
                    if not self._cancelled:
                        self.too_short.emit()
                    return

                language = lang
                if confident:
                    self.language_locked.emit(language)
                engine_handle = _engine_for(language)
                cleaner_unloaded = (
                    val.cleaner_required
                    and getattr(self._pipeline.cleaner, "_obj", None) is None
                )
                engine_unloaded = getattr(engine_handle, "_obj", None) is None
                if cleaner_unloaded or engine_unloaded:
                    self.stage.emit("loading")
                if val.cleaner_required:
                    self.stage.emit("cleaning")
                    cleaner = self._pipeline.cleaner.acquire()
                else:
                    cleaner = None
                engine = engine_handle.acquire()
                if self._cancelled:
                    return
                remaining_raw = full_raw
            else:
                remaining_raw, _ = self._recorder.read_since(cursor)
                self._recorder.stop_array()
                if self._cancelled:
                    return

            assert engine is not None
            if remaining_raw.size > 0:
                if cleaner is not None:
                    self.stage.emit("cleaning")
                rem_16k = self._clean_audio(cleaner, remaining_raw, sample_rate)
                if self._cancelled:
                    return
                if rem_16k.size > 0:
                    open_16k = (
                        rem_16k
                        if open_16k.size == 0
                        else np.concatenate([open_16k, rem_16k])
                    )

            cleaner = None
            self._pipeline.cleaner.release()

            if open_16k.size > 0:
                self.stage.emit("transcribing")
                for chunk in split_chunks_16k(
                    open_16k, MAX_CHUNK_SECONDS, VAD_MIN_SILENCE_MS
                ):
                    if self._cancelled:
                        return
                    voiced = self._voiced(chunk)
                    if voiced.size == 0:
                        continue
                    tail = engine.transcribe_array(voiced, language)
                    if self._cancelled:
                        return
                    if tail:
                        committed_parts.append(tail)

            engine = None
            if engine_handle is not None:
                engine_handle.release()
                engine_handle = None

            if self._cancelled:
                return
            full_transcript = " ".join(committed_parts).strip()
            if (
                language == "en"
                and settings.formatter_enabled
                and should_format_english(full_transcript)
            ):
                self.stage.emit("formatting")
                final_text = self._pipeline.formatter.format(full_transcript)
                if self._cancelled:
                    return
            else:
                final_text = full_transcript

            if self._cancelled:
                return
            if final_text and settings.transliteration_enabled and language != "en":
                final_text = transliterate_text(final_text, language)
            if self._cancelled:
                return
            if final_text and settings.post_process_enabled:
                final_text = run_post_process(
                    final_text,
                    language=language,
                    is_cancelled=lambda: self._cancelled,
                )
            if self._cancelled:
                return
            # Append signature after all text transforms so it always lands at the end.
            if final_text and settings.signature_enabled:
                final_text = append_signature(final_text)
            copied = output.deliver(final_text) if final_text else False
            self.finished_result.emit(language, final_text, copied)
        except Exception as error:
            LOGGER.exception("Live session failed")
            try:
                self._recorder.stop_array()
            except Exception:
                LOGGER.exception("Failed to stop recorder after session error")
            self.failed.emit(str(error))
        finally:
            cleaner = None
            engine = None
            open_16k = np.empty(0, dtype=np.float32)
            self._pipeline.detector.release()
            self._pipeline.cleaner.release()
            if engine_handle is not None:
                engine_handle.release()
            self._pipeline.formatter.release()
            release_memory()

    def _voiced(self, audio_16k: np.ndarray) -> np.ndarray:
        return audio_16k if self._vad is not None else trim_speech_16k(audio_16k)

    def _detect_probs(self, audio_16k: np.ndarray) -> dict[str, float]:
        detector = self._pipeline.detector.acquire()
        try:
            return detector.detect_probs(audio_16k, 16_000)
        finally:
            self._pipeline.detector.release()

    @staticmethod
    def _clean_audio(cleaner, audio: np.ndarray, sample_rate: int) -> np.ndarray:
        if cleaner is None:
            return _to_16k(audio, sample_rate)
        try:
            return cleaner.clean_array(audio, sample_rate)
        except ModelNotInstalledError:
            raise
        except (OSError, RuntimeError, ValueError) as error:
            print(f"Clear failed, using original audio: {error}")
            return _to_16k(audio, sample_rate)
