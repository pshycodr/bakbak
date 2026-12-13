import json
import tempfile
import unittest
from pathlib import Path

from models.registry import (
    get_entry,
    index_registry,
    load_registry,
    validate_registry_data,
)


class RegistryTests(unittest.TestCase):
    def test_shipped_registry_validates_and_has_tier_a_and_components(self) -> None:
        entries = load_registry()
        by_id = index_registry(entries)

        for required_id in (
            "hima-asr-onnx-int8",
            "whisper-small.en",
            "whisper-large-v3",
            "whisper-large-v3-turbo",
            "parakeet-tdt-0.6b-v2",
            "parakeet-tdt-0.6b-v3",
            "parakeet-tdt_ctc-110m",
            "parakeet-unified-en-0.6b",
            "canary-1b-v2",
            "canary-180m-flash",
            "sensevoice-small",
            "qwen3-asr-0.6b",
            "fun-asr-nano",
            "cohere-transcribe-03-2026",
            "language-detector",
            "clear-studio",
            "clear-natural",
            "s1-mini",
        ):
            entry = get_entry(entries, required_id)
            self.assertIsNotNone(entry, f"missing {required_id}")
            assert entry is not None
            self.assertEqual(len(entry.source.revision), 40, required_id)
            self.assertGreater(entry.total_bytes, 0, required_id)
            self.assertTrue(len(entry.files) > 0, required_id)

        self.assertEqual(by_id["canary-qwen-2.5b"].status, "unavailable")
        self.assertEqual(by_id["voxtral-mini-3b-2507"].status, "unavailable")

    def test_duplicate_id_rejected(self) -> None:
        entries = json.loads(
            (
                Path(__file__).resolve().parent.parent
                / "src"
                / "models"
                / "registry.json"
            ).read_text(encoding="utf-8")
        )
        with self.assertRaises(ValueError):
            validate_registry_data([entries[0], entries[0]])

    def test_total_bytes_mismatch_rejected(self) -> None:
        entries = json.loads(
            (
                Path(__file__).resolve().parent.parent
                / "src"
                / "models"
                / "registry.json"
            ).read_text(encoding="utf-8")
        )
        bad = dict(entries[0])
        bad["total_bytes"] = int(bad["total_bytes"]) + 1
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "reg.json"
            p.write_text(json.dumps([bad]), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_registry(p)
