import sys
import unittest
from pathlib import Path
from typing import cast
from unittest.mock import patch

import numpy as np
from PySide6.QtCore import QCoreApplication

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from audio.recorder import Recorder
from audio.speech_gate import FRAME_SAMPLES, SAMPLE_RATE, SpeechGate, choose_language
from core.live_session import LiveSession
from core.pipeline import Pipeline

_APP = QCoreApplication.instance() or QCoreApplication([])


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


class ScriptedRecorder:
    sample_rate = SAMPLE_RATE

    def __init__(self, chunks: list[np.ndarray]) -> None:
        self._chunks = chunks
        self._index = 0
        self._buffer = np.empty(0, dtype=np.float32)

    def read_since(self, start_sample: int) -> tuple[np.ndarray, int]:
        if self._index < len(self._chunks):
            self._buffer = np.concatenate([self._buffer, self._chunks[self._index]])
            self._index += 1
        return self._buffer[start_sample:], self._buffer.size

    def stop_array(self) -> np.ndarray:
        while self._index < len(self._chunks):
            self._buffer = np.concatenate([self._buffer, self._chunks[self._index]])
            self._index += 1
        return self._buffer


def _energy_vad(frame: np.ndarray) -> float:
    return 1.0 if float(np.max(np.abs(frame))) > 0.1 else 0.0


def _speech(seconds: float) -> np.ndarray:
    return np.full(int(seconds * SAMPLE_RATE), 0.5, dtype=np.float32)


def _silence(seconds: float) -> np.ndarray:
    return np.zeros(int(seconds * SAMPLE_RATE), dtype=np.float32)


class SpeechGateTests(unittest.TestCase):
    def test_ten_seconds_silence_pastes_nothing(self) -> None:
        recorder = ScriptedRecorder([_silence(10.0)])
        pipeline = FakePipeline({"hi": 0.9, "en": 0.1})
        session = LiveSession(pipeline, recorder, fallback="en", vad=_energy_vad)
        results: list[tuple[str, str, bool]] = []
        too_short: list[bool] = []
        session.finished_result.connect(lambda l, t, c: results.append((l, t, c)))
        session.too_short.connect(lambda: too_short.append(True))
        session.request_stop()

        with patch("core.live_session.output.deliver", return_value=True) as deliver:
            session.run()

        deliver.assert_not_called()
        self.assertEqual(results, [])
        self.assertEqual(too_short, [True])
        self.assertEqual(pipeline.detector_impl.calls, [])

    def test_two_seconds_english_then_long_silence_detects_english(self) -> None:
        recorder = ScriptedRecorder([_speech(2.0), _silence(8.0)])
        pipeline = FakePipeline({"en": 0.9, "hi": 0.1})
        session = LiveSession(pipeline, recorder, fallback="hi", vad=_energy_vad)
        results: list[tuple[str, str, bool]] = []
        session.finished_result.connect(lambda l, t, c: results.append((l, t, c)))
        session.request_stop()

        with patch("core.live_session.output.deliver", return_value=True):
            session.run()

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0][0], "en")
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
        recorder = ScriptedRecorder([short_word])
        pipeline = FakePipeline({"hi": 0.99, "en": 0.01})
        session = LiveSession(pipeline, recorder, fallback="bn", vad=_energy_vad)
        results: list[tuple[str, str, bool]] = []
        session.finished_result.connect(lambda l, t, c: results.append((l, t, c)))
        session.request_stop()

        with patch("core.live_session.output.deliver", return_value=True):
            session.run()

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0][0], "bn")
        self.assertEqual(pipeline.detector_impl.calls, [])

    @staticmethod
    def _make_session(
        pipeline: FakePipeline, recorder: ScriptedRecorder
    ) -> LiveSession:
        return LiveSession(
            cast(Pipeline, cast(object, pipeline)),
            cast(Recorder, cast(object, recorder)),
            fallback="en",
            vad=_energy_vad,
        )

    def test_cancel_during_transcribe_skips_deliver_and_finished(self) -> None:
        recorder = ScriptedRecorder([_speech(2.0)])
        pipeline = FakePipeline({"en": 0.9, "hi": 0.1})
        session = self._make_session(pipeline, recorder)
        results: list[tuple[str, str, bool]] = []
        session.finished_result.connect(lambda l, t, c: results.append((l, t, c)))

        class CancellingEngine(FakeEngine):
            def transcribe_array(self, audio_16k: np.ndarray, language: str) -> str:
                del audio_16k
                session.cancel()
                return f"late({language})"

        pipeline.transcriber = FakeTranscriber(CancellingEngine())
        session.request_stop()

        with patch("core.live_session.output.deliver", return_value=True) as deliver:
            session.run()

        deliver.assert_not_called()
        self.assertEqual(results, [])

    def test_cancel_during_format_skips_deliver_and_finished(self) -> None:
        recorder = ScriptedRecorder([_speech(2.0)])
        pipeline = FakePipeline({"en": 0.9, "hi": 0.1})
        session = self._make_session(pipeline, recorder)
        results: list[tuple[str, str, bool]] = []
        session.finished_result.connect(lambda l, t, c: results.append((l, t, c)))

        class CancellingFormatter(FakeHandle):
            def format(self, text: str) -> str:
                session.cancel()
                return f"formatted:{text}"

        pipeline.formatter = CancellingFormatter(None)
        session.request_stop()

        with patch("core.live_session.output.deliver", return_value=True) as deliver:
            session.run()

        deliver.assert_not_called()
        self.assertEqual(results, [])

    def test_cancel_during_detect_skips_transcribe_and_deliver(self) -> None:
        recorder = ScriptedRecorder([_speech(2.0)])
        pipeline = FakePipeline({"en": 0.9, "hi": 0.1})
        session = self._make_session(pipeline, recorder)
        results: list[tuple[str, str, bool]] = []
        locked: list[str] = []
        session.finished_result.connect(lambda l, t, c: results.append((l, t, c)))
        session.language_locked.connect(locked.append)

        class CancellingDetector(FakeDetector):
            def detect_probs(self, audio: np.ndarray, sample_rate: int = SAMPLE_RATE):
                session.cancel()
                return super().detect_probs(audio, sample_rate)

        pipeline.detector_impl = CancellingDetector({"en": 0.9, "hi": 0.1})
        pipeline.detector = FakeHandle(pipeline.detector_impl)
        session.request_stop()

        with patch("core.live_session.output.deliver", return_value=True) as deliver:
            session.run()

        deliver.assert_not_called()
        self.assertEqual(results, [])
        self.assertEqual(locked, [])

    def test_cancel_during_post_process_skips_deliver_and_finished(self) -> None:
        from unittest.mock import PropertyMock

        from constants.settings import settings

        recorder = ScriptedRecorder([_speech(2.0)])
        pipeline = FakePipeline({"en": 0.9, "hi": 0.1})
        session = self._make_session(pipeline, recorder)
        results: list[tuple[str, str, bool]] = []
        session.finished_result.connect(lambda l, t, c: results.append((l, t, c)))
        session.request_stop()

        def cancel_hook(text: str, **_kwargs: object) -> str:
            session.cancel()
            return f"post:{text}"

        with (
            patch.object(
                type(settings),
                "post_process_enabled",
                new_callable=PropertyMock,
                return_value=True,
            ),
            patch("core.live_session.run_post_process", side_effect=cancel_hook),
            patch("core.live_session.output.deliver", return_value=True) as deliver,
        ):
            session.run()

        deliver.assert_not_called()
        self.assertEqual(results, [])

    def test_unexpected_error_stops_recorder_and_emits_failed(self) -> None:
        recorder = ScriptedRecorder([_speech(2.0)])
        pipeline = FakePipeline({"en": 0.9, "hi": 0.1})
        session = self._make_session(pipeline, recorder)
        errors: list[str] = []
        session.failed.connect(errors.append)

        class ExplodingEngine(FakeEngine):
            def transcribe_array(self, audio_16k: np.ndarray, language: str) -> str:
                del audio_16k, language
                raise KeyError("unexpected boom")

        pipeline.transcriber = FakeTranscriber(ExplodingEngine())
        session.request_stop()

        with (
            patch.object(
                recorder, "stop_array", wraps=recorder.stop_array
            ) as stop_mock,
            patch("core.live_session.output.deliver", return_value=True) as deliver,
        ):
            session.run()

        stop_mock.assert_called()
        deliver.assert_not_called()
        self.assertEqual(len(errors), 1)
        self.assertIn("unexpected boom", errors[0])


if __name__ == "__main__":
    unittest.main()
