import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from PySide6.QtCore import QCoreApplication

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from audio.speech_gate import SAMPLE_RATE
from core.live_session import LiveSession
from models.engines import HimaEngine, WhisperEngine

_APP = QCoreApplication.instance() or QCoreApplication([])


class _FakeHimaModel:
    def __init__(self) -> None:
        self.calls: list[tuple[int, str | None, str, int | None]] = []

    def transcribe(
        self,
        audio: np.ndarray,
        language: str | None = None,
        style: str = "native",
        sampling_rate: int | None = None,
    ) -> str:
        self.calls.append((audio.size, language, style, sampling_rate))
        return "ok"


class _FakeWhisperModel:
    def __init__(self) -> None:
        self.calls: list[dict[str, object]] = []

    def transcribe(self, audio: np.ndarray, **kwargs: object):
        del audio
        self.calls.append(kwargs)
        return [], None


class _FakeHandle:
    def __init__(self, obj) -> None:
        self._obj = obj

    def acquire(self):
        return self._obj

    def release(self) -> None:
        pass

    def format(self, text: str) -> str:
        return text


class _RecordingEngine:
    def __init__(self) -> None:
        self.temps: list[object] = []

    def transcribe_array(
        self,
        audio_16k: np.ndarray,
        language: str,
        temperature: float | tuple[float, ...] | None = None,
    ) -> str:
        del audio_16k, language
        self.temps.append(temperature)
        return "word"


class _FakeDetector:
    def detect_probs(self, audio: np.ndarray, sample_rate: int = SAMPLE_RATE):
        del audio, sample_rate
        return {"en": 0.99}


class _FakeCleaner:
    def clean_array(self, audio: np.ndarray, sample_rate: int) -> np.ndarray:
        n = int(audio.size * SAMPLE_RATE / sample_rate)
        return np.zeros(n, dtype=np.float32)


class _FakeTranscriber:
    def __init__(self, engine: _RecordingEngine) -> None:
        self._handle = _FakeHandle(engine)

    def engine_for(self, language: str) -> _FakeHandle:
        del language
        return self._handle


class _FakePipeline:
    def __init__(self, engine: _RecordingEngine) -> None:
        self.detector = _FakeHandle(_FakeDetector())
        self.cleaner = _FakeHandle(_FakeCleaner())
        self.transcriber = _FakeTranscriber(engine)
        self.formatter = _FakeHandle(None)


class _StreamingRecorder:
    sample_rate = SAMPLE_RATE

    def __init__(self, session_ref: list[LiveSession]) -> None:
        self._session_ref = session_ref
        self._step = 0
        self._buffer = np.empty(0, dtype=np.float32)
        self._speech_chunk = np.full(int(1.2 * SAMPLE_RATE), 0.5, dtype=np.float32)

    def read_since(self, start_sample: int) -> tuple[np.ndarray, int]:
        if self._step < 6:
            self._buffer = np.concatenate([self._buffer, self._speech_chunk])
            self._step += 1
            if self._step == 6:
                self._session_ref[0].request_stop()
        return self._buffer[start_sample:], self._buffer.size

    def stop_array(self) -> np.ndarray:
        return self._buffer


class HimaEngineTests(unittest.TestCase):
    def test_transcribe_array_passes_numpy_and_pads_under_1s(self) -> None:
        model = _FakeHimaModel()
        engine = HimaEngine(model, style="mixed")

        short = np.ones(4000, dtype=np.float32)
        self.assertEqual(engine.transcribe_array(short, "bn"), "ok")
        self.assertEqual(model.calls, [(16_000, "bn", "mixed", 16_000)])

        long = np.ones(32_000, dtype=np.float32)
        self.assertEqual(engine.transcribe_array(long, "hi"), "ok")
        self.assertEqual(model.calls[1], (32_000, "hi", "mixed", 16_000))

        over_30s = np.ones(35 * 16_000, dtype=np.float32)
        self.assertEqual(engine.transcribe_array(over_30s, "bn"), "ok ok")
        self.assertGreaterEqual(len(model.calls), 4)
        self.assertTrue(all(c[0] <= 30 * 16_000 for c in model.calls[2:]))


class WhisperTemperatureTests(unittest.TestCase):
    def test_whisper_engine_passes_temperature_only_when_specified(self) -> None:
        model = _FakeWhisperModel()
        engine = WhisperEngine(model)
        clip = np.zeros(16_000, dtype=np.float32)

        engine.transcribe_array(clip, "en")
        engine.transcribe_array(clip, "en", temperature=0.0)

        self.assertEqual(model.calls[0], {"language": "en"})
        self.assertEqual(model.calls[1], {"language": "en", "temperature": 0.0})

    def test_live_session_uses_temperature_zero_for_partials_only(self) -> None:
        engine = _RecordingEngine()
        session_ref: list[LiveSession] = []
        recorder = _StreamingRecorder(session_ref)
        session = LiveSession(
            _FakePipeline(engine),
            recorder,
            vad=lambda frame: 1.0 if float(np.max(np.abs(frame))) > 0.1 else 0.0,
        )
        session_ref.append(session)

        with (
            patch("core.live_session.LIVE_CHUNK_SECONDS", 0.0),
            patch("core.live_session.find_pause_split", return_value=None),
            patch("core.live_session.output.deliver", return_value=True),
        ):
            session.run()

        self.assertGreaterEqual(len(engine.temps), 2)
        self.assertEqual(engine.temps[:-1], [0.0] * (len(engine.temps) - 1))
        self.assertIsNone(engine.temps[-1])


if __name__ == "__main__":
    unittest.main()
