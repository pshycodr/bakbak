import queue
from collections.abc import Callable

import numpy as np
import sounddevice as sd

from constants.config import RECORD_BLOCK_SIZE, RECORD_SAMPLE_RATE

END = "__END__"


class Recorder:
    """Streams mono microphone audio into a queue while reporting RMS levels."""

    def __init__(
        self,
        sample_rate: int = RECORD_SAMPLE_RATE,
        block_size: int = RECORD_BLOCK_SIZE,
    ) -> None:
        self._sample_rate = sample_rate
        self._block_size = block_size
        self._stream: sd.InputStream | None = None
        self._session_id = 0

    @property
    def sample_rate(self) -> int:
        return self._sample_rate

    def start(
        self,
        session_id: int,
        audio_q: queue.Queue,
        on_level: Callable[[float], None] | None = None,
    ) -> None:
        if self._stream is not None:
            return
        self._session_id = session_id

        def callback(
            indata: np.ndarray,
            frames: int,
            time_info: object,
            status: sd.CallbackFlags,
        ) -> None:
            del frames, time_info, status
            mono = indata[:, 0].copy()
            audio_q.put((session_id, mono))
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

    def stop(self, audio_q: queue.Queue | None = None) -> None:
        stream = self._stream
        self._stream = None
        if stream is not None:
            stream.stop()
            stream.close()
            if audio_q is not None:
                audio_q.put((self._session_id, END))
