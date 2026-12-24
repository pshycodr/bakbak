import unittest

from ui.onboarding.constants.languages import (
    LANGUAGE_OPTIONS,
    MODEL_ID_TO_REGISTRY,
)
from ui.onboarding.progress import ProgressTracker
from ui.onboarding.runner_logic import RunnerGame
from ui.onboarding.types.models import Gem, Obstacle
from ui.onboarding.utils.formatting import format_size_mb_gb, load_onboarding_registry


class OnboardingDataTests(unittest.TestCase):
    def test_eleven_languages_with_zwnj(self) -> None:
        self.assertEqual(len(LANGUAGE_OPTIONS), 11)
        by_code = {opt.code: opt for opt in LANGUAGE_OPTIONS}
        for code in ("te", "kn", "ml"):
            self.assertIn("\u200c", by_code[code].word)

    def test_registry_entries_have_real_sizes(self) -> None:
        reg = load_onboarding_registry()
        self.assertEqual(set(reg.keys()), set(MODEL_ID_TO_REGISTRY.keys()))
        self.assertEqual(reg["hima"].total_bytes, 603125900)
        self.assertEqual(reg["detector"].total_bytes, 147882941)
        self.assertEqual(reg["clear"].total_bytes, 24801006)
        self.assertEqual(reg["whisper"].total_bytes, 486098798)
        self.assertEqual(reg["s1-mini"].total_bytes, 484219808)

    def test_size_formatting(self) -> None:
        self.assertEqual(format_size_mb_gb(500 * 1024 * 1024), "500 MB")
        self.assertEqual(format_size_mb_gb(1600 * 1024 * 1024), "1.6 GB")


class ProgressTrackerTests(unittest.TestCase):
    def test_monotonic_percent_with_two_parallel_models(self) -> None:
        tracker = ProgressTracker({"a": 1000, "b": 1000})
        tracker.mark_started(0.0)
        tracker.set_model_done("a", 500, 1000, 0.5)
        snap1 = tracker.sample(0.5)
        self.assertEqual(snap1.percent, 25)
        tracker.set_model_done("a", 100, 1000, 1.0)
        snap2 = tracker.sample(1.0)
        self.assertGreaterEqual(snap2.percent, snap1.percent)
        tracker.set_model_done("b", 500, 1000, 1.5)
        snap3 = tracker.sample(1.5)
        self.assertEqual(snap3.percent, 50)

    def test_stall_detection_and_finish(self) -> None:
        tracker = ProgressTracker({"a": 1000})
        tracker.mark_started(0.0)
        tracker.set_model_done("a", 200, 1000, 0.5)
        stalled = tracker.snapshot(6.0)
        self.assertTrue(stalled.is_stalled)
        self.assertEqual(stalled.speed_bps, 0.0)
        self.assertIn("Connection lost", stalled.eta_text)
        tracker.mark_finished()
        done = tracker.snapshot(7.0)
        self.assertTrue(done.is_finished)
        self.assertEqual(done.percent, 100)
        self.assertEqual(done.eta_text, "All models installed")


class RunnerLogicTests(unittest.TestCase):
    def test_double_jump_clears_tall_obstacle(self) -> None:
        game = RunnerGame(rng=lambda: 0.9)
        game.level = 1
        game.obstacles = [Obstacle(x=260.0, kind="tall", word="क", width=54.0)]
        game.next_spawn = 99.0
        game.down("Space")
        for _ in range(12):
            game.step(0.016)
        game.down("Space")
        for _ in range(45):
            game.step(0.016)
        self.assertEqual(game.lives, 3)
        self.assertGreaterEqual(game.score, 1)

    def test_duck_clears_fly_obstacle(self) -> None:
        game = RunnerGame(rng=lambda: 0.5)
        game.obstacles = [Obstacle(x=220.0, kind="fly", word="um...", width=86.0)]
        game.next_spawn = 99.0
        game.down("ArrowDown")
        for _ in range(45):
            game.step(0.016)
        game.up("ArrowDown")
        self.assertEqual(game.lives, 3)
        self.assertGreaterEqual(game.score, 1)

    def test_four_gems_give_life_capped_at_three(self) -> None:
        game = RunnerGame(rng=lambda: 0.1)
        game.next_spawn = 99.0
        game.lives = 2
        for _ in range(4):
            game.gems = [Gem(x=155.0, height=40.0)]
            game.step(0.01)
        self.assertEqual(game.lives, 3)
        self.assertEqual(game.spell, 0)
        game.gems = [Gem(x=155.0, height=40.0)]
        game.step(0.01)
        self.assertEqual(game.lives, 3)

    def test_level_and_speed_cap(self) -> None:
        game = RunnerGame(rng=lambda: 0.1)
        game.next_spawn = 99.0
        game.score = 16
        game.step(0.016)
        self.assertEqual(game.level, 2)
        game.score = 200
        game.step(0.016)
        self.assertEqual(game.speed, 720.0)


if __name__ == "__main__":
    unittest.main()
