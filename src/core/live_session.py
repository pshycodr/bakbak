import math
import threading
import time

import numpy as np
from PySide6.QtCore import QThread, Signal
from scipy.signal import resample_poly

from audio.recorder import Recorder
from audio.vad import find_pause_split, split_chunks_16k
from constants.config import (
    DETECT_SECONDS,
    LIVE_CHUNK_SECONDS,
    MAX_CHUNK_SECONDS,
    MIN_RECORD_SECONDS,
    VAD_MIN_SILENCE_MS,
)
from core.pipeline import Pipeline
from system import output


def _to_16k(audio: np.ndarray, sample_rate: int) -> np.ndarray:
    if sample_rate == 16_000 or audio.size == 0:
        return audio.astype(np.float32, copy=False)
    divisor = math.gcd(16_000, sample_rate)
    return resample_poly(audio, 16_000 // divisor, sample_rate // divisor).astype(
        np.float32
    )


class LiveSession(QThread):
    """Runs language detection, VAD-chunked live transcription, and incremental finalization."""

    partial_transcript = Signal(str)
    stage = Signal(str)
    finished_result = Signal(str, str, bool)
    too_short = Signal()
    failed = Signal(str)

    def __init__(self, pipeline: Pipeline, recorder: Recorder) -> None:
        super().__init__()
        self._pipeline = pipeline
        self._recorder = recorder
        self._stop_event = threading.Event()
        self._cancelled = False

    def request_stop(self) -> None:
        self._stop_event.set()

    def cancel(self) -> None:
        self._cancelled = True
        self._stop_event.set()

    def run(self) -> None:
        language: str | None = None
        cleaner = None
        engine_handle = None
        engine = None
        sample_rate = self._recorder.sample_rate
        cursor = 0
        open_16k = np.empty(0, dtype=np.float32)
        committed_parts: list[str] = []
        last_live_at = 0.0

        try:
            while (
                not self._stop_event.is_set()
                and self._recorder.duration_seconds() < DETECT_SECONDS
            ):
                time.sleep(0.05)

            if self._cancelled:
                self._recorder.stop_array()
                return

            if not self._stop_event.is_set():
                head, _ = self._recorder.read_since(0)
                language = self._detect_language(head, sample_rate)
                cleaner = self._pipeline.cleaner.acquire()
                engine_handle = self._pipeline.transcriber.engine_for(language)
                engine = engine_handle.acquire()

            while not self._stop_event.is_set():
                new_raw, next_cursor = self._recorder.read_since(cursor)
                if new_raw.size > 0:
                    cursor = next_cursor
                    assert cleaner is not None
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
                    text = engine.transcribe_array(closed_chunk, language)
                    if text:
                        committed_parts.append(text)
                        self.partial_transcript.emit(" ".join(committed_parts))
                    last_live_at = time.monotonic()
                    continue

                now = time.monotonic()
                if open_16k.size >= 8_000 and now - last_live_at >= LIVE_CHUNK_SECONDS:
                    provisional = engine.transcribe_array(open_16k, language)
                    display = (
                        [*committed_parts, provisional]
                        if provisional
                        else committed_parts
                    )
                    self.partial_transcript.emit(" ".join(display))
                    last_live_at = now
                else:
                    time.sleep(0.1)

            remaining_raw, _ = self._recorder.read_since(cursor)
            self._recorder.stop_array()
            if self._cancelled:
                return

            total_samples = open_16k.size * (sample_rate // 16_000) + remaining_raw.size
            if not committed_parts and total_samples < int(
                sample_rate * MIN_RECORD_SECONDS
            ):
                self.too_short.emit()
                return

            if language is None:
                self.stage.emit("transcribing")
                language = self._detect_language(remaining_raw, sample_rate)
                cleaner = self._pipeline.cleaner.acquire()
                engine_handle = self._pipeline.transcriber.engine_for(language)
                engine = engine_handle.acquire()

            assert cleaner is not None and engine is not None
            if remaining_raw.size > 0:
                self.stage.emit("cleaning")
                rem_16k = self._clean_audio(cleaner, remaining_raw, sample_rate)
                if rem_16k.size > 0:
                    open_16k = (
                        rem_16k
                        if open_16k.size == 0
                        else np.concatenate([open_16k, rem_16k])
                    )

            self._pipeline.cleaner.release()
            cleaner = None

            if open_16k.size > 0:
                self.stage.emit("transcribing")
                for chunk in split_chunks_16k(
                    open_16k, MAX_CHUNK_SECONDS, VAD_MIN_SILENCE_MS
                ):
                    tail = engine.transcribe_array(chunk, language)
                    if tail:
                        committed_parts.append(tail)

            if engine_handle is not None:
                engine_handle.release()
                engine_handle = None

            full_transcript = " ".join(committed_parts).strip()
            if language == "en" and full_transcript:
                self.stage.emit("formatting")
                final_text = self._pipeline.formatter.format(full_transcript)
            else:
                final_text = full_transcript

            copied = output.deliver(final_text) if final_text else False
            self.finished_result.emit(language, final_text, copied)
        except (OSError, RuntimeError, ValueError) as error:
            self._recorder.stop_array()
            self.failed.emit(str(error))
        finally:
            self._pipeline.detector.release()
            self._pipeline.cleaner.release()
            if engine_handle is not None:
                engine_handle.release()
            self._pipeline.formatter.release()

    def _detect_language(self, audio: np.ndarray, sample_rate: int) -> str:
        detector = self._pipeline.detector.acquire()
        try:
            return detector.detect_array(audio, sample_rate)
        finally:
            self._pipeline.detector.release()

    @staticmethod
    def _clean_audio(cleaner, audio: np.ndarray, sample_rate: int) -> np.ndarray:
        try:
            return cleaner.clean_array(audio, sample_rate)
        except (OSError, RuntimeError, ValueError) as error:
            print(f"Clear failed, using original audio: {error}")
            return _to_16k(audio, sample_rate)
