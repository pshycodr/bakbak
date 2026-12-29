import unittest

from constants.validation import validate_config


class ValidationTests(unittest.TestCase):
    def test_requires_at_least_one_engine(self) -> None:
        res = validate_config(
            whisper_enabled=False,
            hima_enabled=False,
            english_engine="whisper",
            cleaner_enabled=True,
            formatter_enabled=True,
        )
        self.assertFalse(res.valid)
        self.assertTrue(res.errors)

    def test_both_preset_requires_detector_and_all_models(self) -> None:
        res = validate_config(
            whisper_enabled=True,
            hima_enabled=True,
            english_engine="whisper",
            cleaner_enabled=True,
            formatter_enabled=True,
        )
        self.assertTrue(res.valid)
        self.assertFalse(res.warnings)
        self.assertFalse(res.english_engine_locked)
        self.assertEqual(res.effective_english_engine, "whisper")
        self.assertTrue(res.detector_required)
        self.assertTrue(res.formatter_required)
        self.assertEqual(
            set(res.required_models),
            {"whisper", "hima", "detector", "clear", "s1-mini"},
        )

    def test_english_only_preset_skips_detector_and_warns_hima(self) -> None:
        res = validate_config(
            whisper_enabled=True,
            hima_enabled=False,
            english_engine="hima",
            cleaner_enabled=True,
            formatter_enabled=True,
        )
        self.assertTrue(res.valid)
        self.assertTrue(res.warnings)
        self.assertTrue(res.english_engine_locked)
        self.assertEqual(res.effective_english_engine, "whisper")
        self.assertFalse(res.detector_required)
        self.assertTrue(res.formatter_required)
        self.assertEqual(set(res.required_models), {"whisper", "clear", "s1-mini"})

    def test_indic_only_preset_skips_detector_and_keeps_formatter(self) -> None:
        res = validate_config(
            whisper_enabled=False,
            hima_enabled=True,
            english_engine="whisper",
            cleaner_enabled=True,
            formatter_enabled=True,
        )
        self.assertTrue(res.valid)
        self.assertFalse(res.warnings)
        self.assertTrue(res.english_engine_locked)
        self.assertEqual(res.effective_english_engine, "hima")
        self.assertFalse(res.detector_required)
        self.assertTrue(res.formatter_required)
        self.assertEqual(set(res.required_models), {"hima", "clear", "s1-mini"})

    def test_both_engines_with_hima_for_english_keeps_s1_mini(self) -> None:
        res = validate_config(
            whisper_enabled=True,
            hima_enabled=True,
            english_engine="hima",
            cleaner_enabled=False,
            formatter_enabled=True,
        )
        self.assertTrue(res.valid)
        self.assertTrue(res.detector_required)
        self.assertFalse(res.cleaner_required)
        self.assertTrue(res.formatter_required)
        self.assertEqual(
            set(res.required_models), {"whisper", "hima", "detector", "s1-mini"}
        )


if __name__ == "__main__":
    unittest.main()
