import os
import tempfile
import threading
from collections.abc import Callable

import numpy as np
import sounddevice as sd
import soundfile as sf

from constants.config import MIN_RECORD_SECONDS, RECORD_BLOCK_SIZE, RECORD_SAMPLE_RATE


class Recorder:
    """Captures mono microphone audio to a temporary WAV file while reporting RMS levels."""

    def __init__(
        self,
        sample_rate: int = RECORD_SAMPLE_RATE,
        block_size: int = RECORD_BLOCK_SIZE,
        min_seconds: float = MIN_RECORD_SECONDS,
    ) -> None:
        self._sample_rate = sample_rate
        self._block_size = block_size
        self._min_seconds = min_seconds
        self._lock = threading.Lock()
        self._chunks: list[np.ndarray] = []
        self._stream: sd.InputStream | None = None

    def start(self, on_level: Callable[[float], None] | None = None) -> None:
        if self._stream is not None:
            return

        with self._lock:
            self._chunks = []

        def callback(
            indata: np.ndarray,
            frames: int,
            time_info: object,
            status: sd.CallbackFlags,
        ) -> None:
            del frames, time_info, status
            mono = indata[:, 0].copy()
            with self._lock:
                self._chunks.append(mono)
            if on_level is not None:
                rms = float(np.sqrt(np.mean(mono * mono)))
                on_level(rms)

        stream = sd.InputStream(
            samplerate=self._sample_rate,
            channels=1,
            dtype="float32",
            blocksize=self._block_size,
            callback=callback,
        )
        stream.start()
        self._stream = stream

    def stop(self) -> str | None:
        stream = self._stream
        self._stream = None
        if stream is not None:
            stream.stop()
            stream.close()

        with self._lock:
            chunks = self._chunks
            self._chunks = []

        if not chunks:
            return None

        audio = np.concatenate(chunks)
        if audio.size < int(self._sample_rate * self._min_seconds):
            return None

        fd, path = tempfile.mkstemp(suffix=".wav", prefix="rec_")
        os.close(fd)
        sf.write(path, audio, self._sample_rate, subtype="PCM_16")
        return path
