import queue
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from audio.recorder import END
from audio.speech_gate import FRAME_SAMPLES, SAMPLE_RATE, SpeechGate, choose_language
from core.workers import CleanerWorker, PartialSlot, TranscriberWorker


class FakeHandle:
    def __init__(self, obj) -> None:
        self._obj = obj

    def acquire(self):
        return self._obj

    def release(self) -> None:
        pass

    def format(self, text: str) -> str:
        return text


class FakeDetector:
    def __init__(self, probs: dict[str, float]) -> None:
        self._probs = probs
        self.calls: list[int] = []

    def detect_probs(self, audio: np.ndarray, sample_rate: int = SAMPLE_RATE):
        del sample_rate
        self.calls.append(audio.size)
        return self._probs


class FakeCleaner:
    def clean_array(self, audio: np.ndarray, sample_rate: int) -> np.ndarray:
        n = int(audio.size * SAMPLE_RATE / sample_rate)
        return np.zeros(n, dtype=np.float32)


class FakeEngine:
    def transcribe_array(self, audio_16k: np.ndarray, language: str) -> str:
        if audio_16k.size == 0:
            return ""
        return f"text({language})"


class FakeTranscriber:
    def __init__(self, engine: FakeEngine) -> None:
        self._handle = FakeHandle(engine)

    def engine_for(self, language: str) -> FakeHandle:
        del language
        return self._handle


class FakePipeline:
    def __init__(self, probs: dict[str, float]) -> None:
        self.detector_impl = FakeDetector(probs)
        self.detector = FakeHandle(self.detector_impl)
        self.cleaner = FakeHandle(FakeCleaner())
        self.transcriber = FakeTranscriber(FakeEngine())
        self.formatter = FakeHandle(None)


def _energy_vad(frame: np.ndarray) -> float:
    return 1.0 if float(np.max(np.abs(frame))) > 0.1 else 0.0


def _speech(seconds: float) -> np.ndarray:
    return np.full(int(seconds * SAMPLE_RATE), 0.5, dtype=np.float32)


def _silence(seconds: float) -> np.ndarray:
    return np.zeros(int(seconds * SAMPLE_RATE), dtype=np.float32)


def _run_session(
    chunks: list[np.ndarray],
    probs: dict[str, float],
    fallback: str = "en",
) -> tuple[list[tuple[str, int, object]], FakePipeline]:
    audio_q: queue.Queue = queue.Queue()
    clean_q: queue.Queue = queue.Queue()
    slot = PartialSlot()
    pipeline = FakePipeline(probs)
    events: list[tuple[str, int, object]] = []

    cleaner = CleanerWorker(
        pipeline,
        audio_q,
        clean_q,
        slot,
        sample_rate=SAMPLE_RATE,
        vad_factory=lambda: _energy_vad,
    )
    transcriber = TranscriberWorker(
        pipeline,
        clean_q,
        slot,
        lambda kind, sid, payload: events.append((kind, sid, payload)),
    )
    cleaner.start()
    transcriber.start()

    audio_q.put((1, ("begin", fallback)))
    for chunk in chunks:
        audio_q.put((1, chunk))
    audio_q.put((1, END))

    audio_q.put(None)
    cleaner.join(timeout=5.0)
    clean_q.put(None)
    transcriber.join(timeout=5.0)
    return events, pipeline


class WorkerPipelineTests(unittest.TestCase):
    def test_ten_seconds_silence_pastes_nothing(self) -> None:
        with patch("core.workers.output.deliver", return_value=True) as deliver:
            events, pipeline = _run_session([_silence(10.0)], {"hi": 0.9, "en": 0.1})

        deliver.assert_not_called()
        self.assertEqual([e[0] for e in events], ["too_short"])
        self.assertEqual(pipeline.detector_impl.calls, [])

    def test_two_seconds_english_then_long_silence_detects_english(self) -> None:
        with patch("core.workers.output.deliver", return_value=True):
            events, pipeline = _run_session(
                [_speech(2.0), _silence(8.0)], {"en": 0.9, "hi": 0.1}, fallback="hi"
            )

        finals = [e for e in events if e[0] == "final"]
        self.assertEqual(len(finals), 1)
        self.assertEqual(finals[0][2][0], "en")
        self.assertEqual(len(pipeline.detector_impl.calls), 1)
        self.assertLess(pipeline.detector_impl.calls[0], 3 * SAMPLE_RATE)

    def test_long_silence_then_speech_waits_for_speech(self) -> None:
        gate = SpeechGate(_energy_vad)
        detect_calls = 0

        def detect(_audio: np.ndarray) -> dict[str, float]:
            nonlocal detect_calls
            detect_calls += 1
            return {"en": 0.95, "hi": 0.05}

        gate.push(_silence(8.0))
        lang, _ = choose_language(
            gate, detect, {"en", "hi"}, fallback="hi", released=False
        )
        self.assertIsNone(lang)
        self.assertEqual(detect_calls, 0)

        gate.push(_speech(2.0))
        lang, _ = choose_language(
            gate, detect, {"en", "hi"}, fallback="hi", released=False
        )
        self.assertIsNone(lang)
        self.assertEqual(detect_calls, 0)

        gate.push(_speech(3.2))
        lang, conf = choose_language(
            gate, detect, {"en", "hi"}, fallback="hi", released=False
        )
        self.assertEqual((lang, conf), ("en", True))
        self.assertEqual(detect_calls, 1)

    def test_short_word_uses_fallback_language(self) -> None:
        short_word = np.full(FRAME_SAMPLES * 10, 0.5, dtype=np.float32)
        with patch("core.workers.output.deliver", return_value=True):
            events, pipeline = _run_session(
                [short_word], {"hi": 0.99, "en": 0.01}, fallback="bn"
            )

        finals = [e for e in events if e[0] == "final"]
        self.assertEqual(len(finals), 1)
        self.assertEqual(finals[0][2][0], "bn")
        self.assertEqual(pipeline.detector_impl.calls, [])

    def test_partial_slot_keeps_only_newest_chunk(self) -> None:
        slot = PartialSlot()
        self.assertTrue(slot.set(1, np.ones(100, dtype=np.float32)))
        self.assertFalse(slot.set(1, np.full(200, 2.0, dtype=np.float32)))
        taken = slot.take(1)
        self.assertIsNotNone(taken)
        assert taken is not None
        self.assertEqual(taken.size, 200)
        self.assertIsNone(slot.take(1))


if __name__ == "__main__":
    unittest.main()
