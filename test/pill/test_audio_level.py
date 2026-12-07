import unittest

from ui.pill.audio_level import AudioLevelTracker, rms_to_level


class AudioLevelTests(unittest.TestCase):
    def test_silence_and_loud_mapping(self) -> None:
        self.assertEqual(rms_to_level(0.0), 0.0)
        self.assertEqual(rms_to_level(1e-4), 0.0)
        self.assertGreater(rms_to_level(0.5), 0.9)
        self.assertEqual(rms_to_level(1.0), 1.0)

    def test_attack_faster_than_release(self) -> None:
        attack_tracker = AudioLevelTracker()
        attack_tracker.push_rms(0.0, timestamp=0.0)
        up = attack_tracker.push_rms(1.0, timestamp=0.03)

        release_tracker = AudioLevelTracker()
        for i in range(20):
            release_tracker.push_rms(1.0, timestamp=i * 0.02)
        before_drop = release_tracker.level_at(0.0)
        after_drop = release_tracker.push_rms(0.0, timestamp=0.41)
        down_fraction = (before_drop - after_drop) / max(before_drop, 1e-6)

        self.assertGreater(up, down_fraction)

    def test_level_at_returns_older_sample_and_resets(self) -> None:
        tracker = AudioLevelTracker()
        self.assertEqual(tracker.level_at(0.1), 0.0)
        tracker.push_rms(0.0, timestamp=1.0)
        tracker.push_rms(0.8, timestamp=1.05)
        tracker.push_rms(0.8, timestamp=1.10)
        tracker.push_rms(0.8, timestamp=1.15)
        older = tracker.level_at(0.15, now=1.15)
        newer = tracker.level_at(0.0, now=1.15)
        self.assertLess(older, newer)

        tracker.reset()
        self.assertEqual(tracker.level_at(0.0), 0.0)


if __name__ == "__main__":
    unittest.main()
