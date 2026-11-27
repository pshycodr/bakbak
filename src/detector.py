import numpy as np
from faster_whisper import WhisperModel, decode_audio

SAMPLE_RATE = 16000
INDIC = ("hi", "bn", "as", "gu", "kn", "ml", "mr", "pa", "ta", "te")


class LanguageDetector:
    def __init__(
        self, model: WhisperModel, english_threshold: float = 0.80, seconds: int = 5
    ):
        self._model = model
        self._english_threshold = english_threshold
        self._samples = seconds * SAMPLE_RATE

    def detect(self, path: str) -> str:
        audio = decode_audio(path, sampling_rate=SAMPLE_RATE, split_stereo=False)
        assert isinstance(audio, np.ndarray)
        if audio.size == 0:
            raise ValueError(f"no audio in {path}")
        _, _, probs = self._model.detect_language(audio[: self._samples])
        return self._choose(dict(probs))

    def _choose(self, probs: dict) -> str:
        scores = {code: probs.get(code, 0.0) for code in ("en", *INDIC)}
        scores["hi"] += probs.get("ur", 0.0)  # count Urdu as Hindi
        total = sum(scores.values())

        # English only when confident, so mixed speech goes to an Indic language
        if total > 0 and scores["en"] / total >= self._english_threshold:
            return "en"

        return max(INDIC, key=lambda code: scores[code])


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        sys.exit("usage: python detector.py audio_file")
    model = WhisperModel("small", device="cpu", compute_type="int8")
    print(LanguageDetector(model).detect(sys.argv[1]))
