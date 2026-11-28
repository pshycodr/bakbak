import math
import threading
import time

import numpy as np
from PySide6.QtCore import QThread, Signal
from scipy.signal import resample_poly

from audio.recorder import Recorder
from constants.config import (
    DETECT_SECONDS,
    LIVE_CHUNK_SECONDS,
    MIN_RECORD_SECONDS,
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
    """Runs language detection, model loading, live transcription, and finalization."""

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
        chunk_samples = int(LIVE_CHUNK_SECONDS * sample_rate)
        cursor = 0
        live_parts: list[str] = []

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
                chunk, next_cursor = self._recorder.read_since(cursor)
                if chunk.size >= chunk_samples:
                    cursor = next_cursor
                    assert cleaner is not None and engine is not None and language
                    clean_16k = self._clean_audio(cleaner, chunk, sample_rate)
                    piece = engine.transcribe_array(clean_16k, language)
                    if piece:
                        live_parts.append(piece)
                        self.partial_transcript.emit(" ".join(live_parts))
                else:
                    time.sleep(0.1)

            full_audio = self._recorder.stop_array()
            if self._cancelled:
                return
            if full_audio.size < int(sample_rate * MIN_RECORD_SECONDS):
                self.too_short.emit()
                return

            if language is None:
                self.stage.emit("transcribing")
                language = self._detect_language(full_audio, sample_rate)
                cleaner = self._pipeline.cleaner.acquire()
                engine_handle = self._pipeline.transcriber.engine_for(language)
                engine = engine_handle.acquire()

            assert cleaner is not None and engine is not None
            self.stage.emit("cleaning")
            clean_16k = self._clean_audio(cleaner, full_audio, sample_rate)
            self._pipeline.cleaner.release()
            cleaner = None

            self.stage.emit("transcribing")
            transcript = engine.transcribe_array(clean_16k, language)
            if engine_handle is not None:
                engine_handle.release()
                engine_handle = None

            if language == "en" and transcript:
                self.stage.emit("formatting")
                final_text = self._pipeline.formatter.format(transcript)
            else:
                final_text = transcript

            copied = output.deliver(final_text) if final_text else False
            self.finished_result.emit(language, final_text, copied)
        except (OSError, RuntimeError, ValueError) as error:
            self._recorder.stop_array()
            self.failed.emit(str(error))
        finally:
            self._pipeline.detector.release()
            if cleaner is not None:
                self._pipeline.cleaner.release()
            if engine_handle is not None:
                engine_handle.release()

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
