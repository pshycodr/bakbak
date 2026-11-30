import logging
import math
import multiprocessing
import queue
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np
from scipy.signal import resample_poly

from audio.recorder import END
from audio.speech_gate import SpeechGate, choose_language
from audio.vad import find_pause_split, split_chunks_16k
from constants.config import (
    ENABLED_LANGUAGES,
    LIVE_CHUNK_SECONDS,
    MAX_CHUNK_SECONDS,
    RECORD_SAMPLE_RATE,
    VAD_MIN_SILENCE_MS,
)
from core.pipeline import Pipeline, build_pipeline
from system import output

logger = logging.getLogger(__name__)


def _to_16k(audio: np.ndarray, sample_rate: int) -> np.ndarray:
    if sample_rate == 16_000 or audio.size == 0:
        return audio.astype(np.float32, copy=False)
    divisor = math.gcd(16_000, sample_rate)
    return resample_poly(audio, 16_000 // divisor, sample_rate // divisor).astype(
        np.float32
    )


class PartialSlot:
    """Coalesces partial transcription jobs so only the newest open chunk is kept."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._session_id: int | None = None
        self._audio: np.ndarray | None = None
        self._pending = False

    def set(self, session_id: int, audio_16k: np.ndarray) -> bool:
        with self._lock:
            self._session_id = session_id
            self._audio = audio_16k
            if self._pending:
                return False
            self._pending = True
            return True

    def take(self, session_id: int) -> np.ndarray | None:
        with self._lock:
            self._pending = False
            if self._session_id != session_id:
                return None
            audio = self._audio
            self._audio = None
            return audio

    def clear(self, session_id: int) -> None:
        with self._lock:
            if self._session_id == session_id:
                self._audio = None
                self._pending = False


@dataclass
class _CleanerState:
    fallback: str
    gate: SpeechGate
    raw_buffer: list[np.ndarray] = field(default_factory=list)
    language: str | None = None
    open_16k: np.ndarray = field(default_factory=lambda: np.empty(0, dtype=np.float32))
    cleaner: object | None = None
    last_partial_at: float = 0.0
    failed: bool = False


class CleanerWorker(threading.Thread):
    """Runs VAD gating, language detection, and audio cleaning off the UI thread."""

    def __init__(
        self,
        pipeline: Pipeline,
        audio_q: queue.Queue,
        clean_q: queue.Queue,
        partial_slot: PartialSlot,
        sample_rate: int = RECORD_SAMPLE_RATE,
        vad_factory: Callable[[], Callable[[np.ndarray], float]] | None = None,
    ) -> None:
        super().__init__(daemon=True, name="cleaner-worker")
        self._pipeline = pipeline
        self._audio_q = audio_q
        self._clean_q = clean_q
        self._partial_slot = partial_slot
        self._sample_rate = sample_rate
        self._vad_factory = vad_factory
        self._states: dict[int, _CleanerState] = {}

    def run(self) -> None:
        while True:
            item = self._audio_q.get()
            if item is None:
                break
            session_id, payload = item
            try:
                self._process(session_id, payload)
            except Exception:
                logger.exception("cleaner failed for session %s", session_id)
                state = self._states.get(session_id)
                if state is not None:
                    state.failed = True
                    state.cleaner = None
                self._pipeline.detector.release()
                self._pipeline.cleaner.release()
                self._partial_slot.clear(session_id)
                self._clean_q.put(("error", session_id, "Cleaning failed"))

    def _process(self, session_id: int, payload: object) -> None:
        if isinstance(payload, tuple) and payload[0] == "begin":
            vad = self._vad_factory() if self._vad_factory is not None else None
            self._states[session_id] = _CleanerState(
                fallback=payload[1],
                gate=SpeechGate(vad),
            )
            return

        state = self._states.get(session_id)
        if state is None:
            return

        if isinstance(payload, str) and payload == END:
            self._finish_session(session_id, state)
            return

        if state.failed:
            return

        assert isinstance(payload, np.ndarray)
        self._process_chunk(session_id, state, payload)

    def _process_chunk(
        self, session_id: int, state: _CleanerState, raw: np.ndarray
    ) -> None:
        if state.language is None:
            state.raw_buffer.append(raw)
            state.gate.push(_to_16k(raw, self._sample_rate))
            lang, confident = choose_language(
                state.gate,
                self._detect_probs,
                ENABLED_LANGUAGES,
                state.fallback,
                released=False,
            )
            if lang is None:
                return
            state.language = lang
            self._clean_q.put(("start", session_id, lang, confident))
            state.cleaner = self._pipeline.cleaner.acquire()
            full_raw = np.concatenate(state.raw_buffer)
            state.raw_buffer.clear()
            state.open_16k = self._clean_audio(state.cleaner, full_raw)
        else:
            cleaned = self._clean_audio(state.cleaner, raw)
            if cleaned.size > 0:
                state.open_16k = (
                    cleaned
                    if state.open_16k.size == 0
                    else np.concatenate([state.open_16k, cleaned])
                )

        while True:
            split_at = find_pause_split(
                state.open_16k, MAX_CHUNK_SECONDS, VAD_MIN_SILENCE_MS
            )
            if split_at is None:
                break
            closed = state.open_16k[:split_at]
            state.open_16k = state.open_16k[split_at:]
            self._partial_slot.clear(session_id)
            self._clean_q.put(("commit", session_id, closed))
            state.last_partial_at = time.monotonic()

        now = time.monotonic()
        if (
            state.open_16k.size >= 8_000
            and now - state.last_partial_at >= LIVE_CHUNK_SECONDS
        ):
            if self._partial_slot.set(session_id, state.open_16k):
                self._clean_q.put(("partial", session_id))
            state.last_partial_at = now

    def _finish_session(self, session_id: int, state: _CleanerState) -> None:
        self._states.pop(session_id, None)
        if state.failed:
            return

        try:
            if state.language is None:
                lang, confident = choose_language(
                    state.gate,
                    self._detect_probs,
                    ENABLED_LANGUAGES,
                    state.fallback,
                    released=True,
                )
                if lang is None:
                    self._clean_q.put(("too_short", session_id, None))
                    return
                state.language = lang
                self._clean_q.put(("start", session_id, lang, confident))
                state.cleaner = self._pipeline.cleaner.acquire()
                if state.raw_buffer:
                    full_raw = np.concatenate(state.raw_buffer)
                    state.raw_buffer.clear()
                    state.open_16k = self._clean_audio(state.cleaner, full_raw)

            self._partial_slot.clear(session_id)
            for chunk in split_chunks_16k(
                state.open_16k, MAX_CHUNK_SECONDS, VAD_MIN_SILENCE_MS
            ):
                self._clean_q.put(("commit", session_id, chunk))
            self._clean_q.put(("end", session_id, state.language))
        finally:
            self._pipeline.detector.release()
            self._pipeline.cleaner.release()

    def _detect_probs(self, audio_16k: np.ndarray) -> dict[str, float]:
        detector = self._pipeline.detector.acquire()
        try:
            return detector.detect_probs(audio_16k, 16_000)
        finally:
            self._pipeline.detector.release()

    def _clean_audio(self, cleaner, raw: np.ndarray) -> np.ndarray:
        try:
            return cleaner.clean_array(raw, self._sample_rate)
        except (OSError, RuntimeError, ValueError) as error:
            logger.warning("Clear failed, using original audio: %s", error)
            return _to_16k(raw, self._sample_rate)


class TranscriberWorker(threading.Thread):
    """Runs ASR transcription and S1-mini formatting off the UI thread."""

    def __init__(
        self,
        pipeline: Pipeline,
        clean_q: queue.Queue,
        partial_slot: PartialSlot,
        post_to_ui: Callable[[str, int, object], None],
    ) -> None:
        super().__init__(daemon=True, name="transcriber-worker")
        self._pipeline = pipeline
        self._clean_q = clean_q
        self._partial_slot = partial_slot
        self._post_to_ui = post_to_ui
        self._committed: dict[int, list[str]] = {}
        self._engines: dict[int, tuple[str, object, object]] = {}

    def run(self) -> None:
        while True:
            item = self._clean_q.get()
            if item is None:
                break
            kind, session_id, *payload = item
            try:
                self._process(kind, session_id, payload)
            except Exception:
                logger.exception("transcriber failed for session %s", session_id)
                self._cleanup_session(session_id)
                self._post_to_ui("error", session_id, "Transcription failed")

    def _process(self, kind: str, session_id: int, payload: list) -> None:
        if kind == "too_short":
            self._post_to_ui("too_short", session_id, None)
            return

        if kind == "error":
            self._cleanup_session(session_id)
            self._post_to_ui("error", session_id, payload[0])
            return

        if kind == "start":
            language, confident = payload
            if confident:
                self._post_to_ui("language", session_id, language)
            handle = self._pipeline.transcriber.engine_for(language)
            engine = handle.acquire()
            self._engines[session_id] = (language, handle, engine)
            self._committed[session_id] = []
            return

        if kind == "partial":
            audio_16k = self._partial_slot.take(session_id)
            entry = self._engines.get(session_id)
            if audio_16k is None or entry is None:
                return
            language, _, engine = entry
            text = engine.transcribe_array(audio_16k, language)
            parts = self._committed.get(session_id, [])
            display = " ".join([*parts, text]) if text else " ".join(parts)
            self._post_to_ui("partial", session_id, display)
            return

        if kind == "commit":
            audio_16k = payload[0]
            entry = self._engines.get(session_id)
            if entry is None:
                return
            language, _, engine = entry
            text = engine.transcribe_array(audio_16k, language)
            if text:
                self._committed.setdefault(session_id, []).append(text)
            self._post_to_ui(
                "partial", session_id, " ".join(self._committed.get(session_id, []))
            )
            return

        if kind == "end":
            language = payload[0]
            entry = self._engines.pop(session_id, None)
            if entry is not None:
                _, handle, _ = entry
                handle.release()

            full_transcript = " ".join(self._committed.pop(session_id, [])).strip()
            if language == "en" and full_transcript:
                self._post_to_ui("stage", session_id, "formatting")
                final_text = self._pipeline.formatter.format(full_transcript)
                self._pipeline.formatter.release()
            else:
                final_text = full_transcript

            copied = output.deliver(final_text) if final_text else False
            self._post_to_ui("final", session_id, (language, final_text, copied))

    def _cleanup_session(self, session_id: int) -> None:
        self._committed.pop(session_id, None)
        entry = self._engines.pop(session_id, None)
        if entry is not None:
            _, handle, _ = entry
            handle.release()
        self._pipeline.formatter.release()


def _worker_process_main(
    audio_q,
    ui_q,
    pipeline_factory: Callable[[], Pipeline] = build_pipeline,
) -> None:
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")
    pipeline = pipeline_factory()
    clean_q: queue.Queue = queue.Queue()
    partial_slot = PartialSlot()

    cleaner = CleanerWorker(pipeline, audio_q, clean_q, partial_slot)
    transcriber = TranscriberWorker(
        pipeline,
        clean_q,
        partial_slot,
        lambda kind, sid, payload: ui_q.put((kind, sid, payload)),
    )
    cleaner.start()
    transcriber.start()
    cleaner.join()
    clean_q.put(None)
    transcriber.join()


class WorkerSupervisor:
    """Runs CleanerWorker and TranscriberWorker in a dedicated spawned process."""

    def __init__(
        self,
        post_to_ui: Callable[[str, int, object], None],
        pipeline_factory: Callable[[], Pipeline] = build_pipeline,
    ) -> None:
        ctx = multiprocessing.get_context("spawn")
        self.audio_q = ctx.Queue()
        self._ui_q = ctx.Queue()
        self._post_to_ui = post_to_ui
        self._process = ctx.Process(
            target=_worker_process_main,
            args=(self.audio_q, self._ui_q, pipeline_factory),
            daemon=True,
        )
        self._bridge = threading.Thread(
            target=self._pump_ui, daemon=True, name="ui-queue-bridge"
        )

    def start(self) -> None:
        self._process.start()
        self._bridge.start()

    def stop(self) -> None:
        self.audio_q.put(None)
        self._ui_q.put(None)
        self._process.join(timeout=2.0)
        if self._process.is_alive():
            self._process.terminate()
        self._bridge.join(timeout=1.0)

    def _pump_ui(self) -> None:
        while True:
            item = self._ui_q.get()
            if item is None:
                break
            kind, sid, payload = item
            self._post_to_ui(kind, sid, payload)
