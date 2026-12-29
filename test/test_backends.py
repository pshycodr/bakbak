import sys
import unittest
from pathlib import Path

import numpy as np
from faster_whisper import decode_audio
from huggingface_hub import snapshot_download

from constants.settings import settings
from models.backends import (
    BackendRunner,
    HimaBackend,
    SherpaBackend,
    UnsupportedLanguage,
    WhisperBackend,
    strip_special_tags,
)
from models.registry import get_entry, index_registry, load_registry


def _rss_mb() -> float:
    for line in Path("/proc/self/status").read_text(encoding="utf-8").splitlines():
        if line.startswith("VmRSS:"):
            return int(line.split()[1]) / 1024.0
    return 0.0


def _local_model_dir(repo: str, revision: str) -> Path:
    slug = repo.replace("/", "--")
    for base in (Path(".cache/huggingface"), settings.models_dir):
        candidate = base / "local" / slug
        if candidate.is_dir():
            return candidate
    try:
        return Path(snapshot_download(repo, revision=revision, local_files_only=True))
    except Exception as exc:
        raise unittest.SkipTest(f"Local model cache missing for {repo}") from exc


class BackendUnitTests(unittest.TestCase):
    def test_strip_special_tags(self) -> None:
        raw = "<|en|><|HAPPY|><|Speech|><|woitn|>  Hello   world  <|bg|>"
        self.assertEqual(strip_special_tags(raw), "Hello world")

    def test_unsupported_language_raises(self) -> None:
        entry = get_entry(load_registry(), "hima-asr-onnx-int8")
        assert entry is not None
        runner = BackendRunner(HimaBackend(entry), entry)
        with self.assertRaises(UnsupportedLanguage):
            runner.transcribe_array(np.zeros(16_000, dtype=np.float32), "fr")

    def test_torch_and_transformers_never_imported(self) -> None:
        self.assertNotIn("torch", sys.modules)
        self.assertNotIn("transformers", sys.modules)

    def test_sherpa_rebuilds_recognizer_for_requested_language(self) -> None:
        from unittest.mock import MagicMock, patch

        by_id = index_registry(load_registry())
        for model_id in ("canary-180m-flash", "cohere-transcribe-03-2026"):
            entry = by_id[model_id]
            backend = SherpaBackend(entry)
            fake_recognizer = MagicMock()
            fake_stream = MagicMock()
            fake_stream.result.text = "bonjour"
            fake_recognizer.create_stream.return_value = fake_stream
            backend._recognizer = fake_recognizer
            backend._sherpa_onnx = MagicMock()
            backend._model_dir = Path("/tmp/fake-model")
            with patch(
                "models.backends.sherpa_backend._create_recognizer",
                return_value=fake_recognizer,
            ) as create_mock:
                result = backend.transcribe_array(
                    np.ones(160, dtype=np.float32), language="fr"
                )
                self.assertEqual(result, "bonjour")
                self.assertEqual(create_mock.call_count, 1)
                self.assertEqual(create_mock.call_args.kwargs["language"], "fr")
                backend.transcribe_array(np.ones(160, dtype=np.float32), language="fr")
                self.assertEqual(create_mock.call_count, 1)


class BackendSmokeTests(unittest.TestCase):
    def test_whisper_smoke_and_five_cycle_release(self) -> None:
        by_id = index_registry(load_registry())
        entry = by_id["whisper-small.en"]
        model_dir = _local_model_dir(entry.source.repo, entry.source.revision)
        audio = decode_audio("audio/en.wav", sampling_rate=16_000, split_stereo=False)
        assert isinstance(audio, np.ndarray)
        clip = audio[: 5 * 16_000].astype(np.float32)

        runner = BackendRunner(WhisperBackend(entry), entry, pad_min_seconds=0.0)
        settled: list[float] = []
        texts: list[str] = []
        for _ in range(5):
            runner.load(model_dir, settings=None)
            texts.append(runner.transcribe_array(clip, "en"))
            runner.release()
            settled.append(_rss_mb())

        self.assertTrue(all(t == texts[0] and len(t) > 0 for t in texts))
        self.assertLess(settled[-1] - settled[0], 60.0)
        self.assertNotIn("torch", sys.modules)
        self.assertNotIn("transformers", sys.modules)

    def test_hima_smoke_and_five_cycle_release(self) -> None:
        by_id = index_registry(load_registry())
        entry = by_id["hima-asr-onnx-int8"]
        model_dir = _local_model_dir(entry.source.repo, entry.source.revision)
        audio = decode_audio(
            "audio/my_clips/hi_01.wav", sampling_rate=16_000, split_stereo=False
        )
        assert isinstance(audio, np.ndarray)
        clip = audio.astype(np.float32)

        runner = BackendRunner(HimaBackend(entry), entry, pad_min_seconds=1.0)
        settled: list[float] = []
        texts: list[str] = []
        for _ in range(5):
            runner.load(model_dir, settings=None)
            texts.append(runner.transcribe_array(clip, "hi"))
            runner.release()
            settled.append(_rss_mb())

        self.assertTrue(all(t == texts[0] and len(t) > 0 for t in texts))
        self.assertLess(settled[-1] - settled[1], 60.0)
        self.assertNotIn("torch", sys.modules)
        self.assertNotIn("transformers", sys.modules)

    def test_sherpa_backend_instantiation_and_supports(self) -> None:
        by_id = index_registry(load_registry())
        entry = by_id["sensevoice-small"]
        backend = SherpaBackend(entry)
        self.assertTrue(backend.supports("en"))
        self.assertFalse(backend.supports("hi"))

    def test_runner_accepts_temperature_and_exposes_live_preview(self) -> None:
        by_id = index_registry(load_registry())
        entry = by_id["parakeet-unified-en-0.6b"]
        runner = BackendRunner(SherpaBackend(entry), entry)
        self.assertFalse(runner.live_preview)
        self.assertEqual(
            runner.transcribe_array(
                np.empty(0, dtype=np.float32), "en", temperature=0.0
            ),
            "",
        )
