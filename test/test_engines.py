import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from models.engines import HimaEngine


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


if __name__ == "__main__":
    unittest.main()
