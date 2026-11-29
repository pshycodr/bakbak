from collections import deque
from collections.abc import Callable

import numpy as np
from faster_whisper.vad import get_vad_model

from constants.config import (
    DETECT_SECONDS,
    MIN_DETECT_CONFIDENCE,
    MIN_SPEECH_SECONDS,
)

SAMPLE_RATE = 16_000
FRAME_SAMPLES = 512
PAD_FRAMES = 6


class SileroFrameVAD:
    """Stateful 512-sample Silero VAD runner using faster-whisper's bundled ONNX."""

    def __init__(self) -> None:
        self._session = get_vad_model().session
        self.reset_states()

    def reset_states(self) -> None:
        self._h = np.zeros((1, 1, 128), dtype=np.float32)
        self._c = np.zeros((1, 1, 128), dtype=np.float32)
        self._context = np.zeros((1, 64), dtype=np.float32)

    def __call__(self, frame: np.ndarray) -> float:
        x = np.concatenate([self._context, frame.reshape(1, FRAME_SAMPLES)], axis=1)
        self._context = frame[-64:].reshape(1, 64)
        out, self._h, self._c = self._session.run(
            None, {"input": x, "h": self._h, "c": self._c}
        )
        return float(np.asarray(out).reshape(-1)[0])


class SpeechGate:
    """Collects only voiced speech frames with pre/post padding for language detection."""

    def __init__(self, vad: Callable[[np.ndarray], float] | None = None) -> None:
        self._vad = vad if vad is not None else SileroFrameVAD()
        if hasattr(self._vad, "reset_states"):
            self._vad.reset_states()
        self._rest = np.empty(0, dtype=np.float32)
        self._pre: deque[np.ndarray] = deque(maxlen=PAD_FRAMES)
        self._frames: list[np.ndarray] = []
        self.voiced = 0
        self._hang = 0

    def push(self, chunk_16k: np.ndarray) -> None:
        if chunk_16k.size == 0:
            return
        self._rest = np.concatenate(
            [self._rest, chunk_16k.astype(np.float32, copy=False)]
        )
        while self._rest.size >= FRAME_SAMPLES:
            frame = self._rest[:FRAME_SAMPLES]
            self._rest = self._rest[FRAME_SAMPLES:]
            if self._vad(frame) >= 0.5:
                self._frames.extend(self._pre)
                self._frames.append(frame)
                self._pre.clear()
                self.voiced += 1
                self._hang = PAD_FRAMES
            elif self._hang > 0:
                self._frames.append(frame)
                self._hang -= 1
            else:
                self._pre.append(frame)

    @property
    def seconds(self) -> float:
        return self.voiced * FRAME_SAMPLES / SAMPLE_RATE

    def audio(self) -> np.ndarray:
        if not self._frames:
            return np.empty(0, dtype=np.float32)
        return np.concatenate(self._frames)


def pick(
    probs: dict[str, float], enabled: set[str] | frozenset[str]
) -> tuple[str | None, float]:
    scores = {lang: probs.get(lang, 0.0) for lang in enabled}
    if "hi" in scores:
        scores["hi"] += probs.get("ur", 0.0)
    total = sum(scores.values())
    if total <= 0.0:
        return None, 0.0
    best = max(scores, key=lambda lang: scores[lang])
    return best, scores[best] / total


def choose_language(
    gate: SpeechGate,
    detect: Callable[[np.ndarray], dict[str, float]],
    enabled: set[str] | frozenset[str],
    fallback: str = "en",
    released: bool = False,
) -> tuple[str | None, bool]:
    """Return (language, is_confident), or (None, False) if undecided or silent."""
    if not released and gate.seconds < DETECT_SECONDS:
        return None, False
    if gate.voiced == 0:
        return None, False
    if gate.seconds < MIN_SPEECH_SECONDS:
        return fallback, False

    lang, conf = pick(detect(gate.audio()), enabled)
    if lang is None:
        return fallback, False
    if gate.seconds < DETECT_SECONDS and conf < MIN_DETECT_CONFIDENCE:
        return fallback, False
    return lang, True
