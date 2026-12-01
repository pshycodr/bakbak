import math

import numpy as np
from faster_whisper import WhisperModel, decode_audio
from scipy.signal import resample_poly

SAMPLE_RATE = 16000
INDIC = ("hi", "bn", "as", "gu", "kn", "ml", "mr", "pa", "ta", "te")


class LanguageDetector:
    def __init__(
        self, model: WhisperModel, english_threshold: float = 0.80, seconds: int = 5
    ):
        self._model: WhisperModel | None = model
        self._english_threshold = english_threshold
        self._samples = seconds * SAMPLE_RATE

    def unload(self) -> None:
        if self._model is not None:
            inner = getattr(self._model, "model", None)
            if inner is not None and hasattr(inner, "unload_model"):
                inner.unload_model()
            self._model = None

    def detect(self, path: str) -> str:
        audio = decode_audio(path, sampling_rate=SAMPLE_RATE, split_stereo=False)
        assert isinstance(audio, np.ndarray)
        if audio.size == 0:
            raise ValueError(f"no audio in {path}")
        return self.detect_array(audio, SAMPLE_RATE)

    def detect_probs(
        self, audio: np.ndarray, sample_rate: int = SAMPLE_RATE
    ) -> dict[str, float]:
        if audio.size == 0:
            raise ValueError("no audio to detect language")
        samples = audio.astype(np.float32, copy=False)
        if sample_rate != SAMPLE_RATE:
            divisor = math.gcd(SAMPLE_RATE, sample_rate)
            samples = resample_poly(
                samples, SAMPLE_RATE // divisor, sample_rate // divisor
            ).astype(np.float32)
        assert self._model is not None
        _, _, probs = self._model.detect_language(samples[: self._samples])
        return dict(probs)

    def detect_array(self, audio: np.ndarray, sample_rate: int = SAMPLE_RATE) -> str:
        return self._choose(self.detect_probs(audio, sample_rate))

    def _choose(self, probs: dict) -> str:
        scores = {code: probs.get(code, 0.0) for code in ("en", *INDIC)}
        scores["hi"] += probs.get("ur", 0.0)
        total = sum(scores.values())

        if total > 0 and scores["en"] / total >= self._english_threshold:
            return "en"

        return max(INDIC, key=lambda code: scores[code])


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        sys.exit("usage: python detector.py audio_file")
    model = WhisperModel("small", device="cpu", compute_type="int8")
    print(LanguageDetector(model).detect(sys.argv[1]))
