import os
import tempfile
import threading
from collections.abc import Callable

import numpy as np
import soundfile as sf

from constants.config import MIN_RECORD_SECONDS, RECORD_BLOCK_SIZE, RECORD_SAMPLE_RATE
from constants.settings import settings
from system.portaudio import sd


class Recorder:
    """Captures mono microphone audio while exposing live snapshots and RMS levels."""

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
        self._total_samples = 0
        self._stream: sd.InputStream | None = None

    @property
    def sample_rate(self) -> int:
        return self._sample_rate

    def duration_seconds(self) -> float:
        with self._lock:
            return self._total_samples / self._sample_rate

    def read_since(self, start_sample: int = 0) -> tuple[np.ndarray, int]:
        with self._lock:
            total = self._total_samples
            if start_sample >= total or not self._chunks:
                return np.empty(0, dtype=np.float32), total
            target = max(0, start_sample)
            needed = total - target
            selected: list[np.ndarray] = []
            collected = 0
            for chunk in reversed(self._chunks):
                selected.append(chunk)
                collected += chunk.size
                if collected >= needed:
                    break
        selected.reverse()
        audio = np.concatenate(selected)
        return audio[audio.size - needed :], total

    def start(self, on_level: Callable[[float], None] | None = None) -> None:
        if self._stream is not None:
            return

        with self._lock:
            self._chunks = []
            self._total_samples = 0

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
                self._total_samples += mono.size
            if on_level is not None:
                rms = float(np.sqrt(np.mean(mono * mono)))
                on_level(rms)

        stream = sd.InputStream(
            samplerate=self._sample_rate,
            channels=1,
            dtype="float32",
            blocksize=self._block_size,
            device=settings.input_device,
            callback=callback,
        )
        try:
            stream.start()
        except Exception:
            stream.close()
            raise
        self._stream = stream

    def stop_array(self) -> np.ndarray:
        stream = self._stream
        self._stream = None
        if stream is not None:
            stream.stop()
            stream.close()

        with self._lock:
            chunks = self._chunks
            self._chunks = []
            self._total_samples = 0

        if not chunks:
            return np.empty(0, dtype=np.float32)
        return np.concatenate(chunks)

    def stop(self) -> str | None:
        audio = self.stop_array()
        if audio.size < int(self._sample_rate * self._min_seconds):
            return None

        fd, path = tempfile.mkstemp(suffix=".wav", prefix="rec_")
        os.close(fd)
        sf.write(path, audio, self._sample_rate, subtype="PCM_16")
        return path
