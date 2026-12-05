import unittest

from PySide6.QtGui import QColor

from ui.pill.easing import (
    back,
    blink_at,
    clamp,
    hash01,
    in_out,
    inn,
    lerp,
    mix_color,
    mod,
    out,
)


class EasingTests(unittest.TestCase):
    def test_known_easing_values(self) -> None:
        self.assertAlmostEqual(out(0.5), 0.875)
        self.assertAlmostEqual(inn(0.5), 0.125)
        self.assertAlmostEqual(in_out(0.5), 0.5)
        self.assertAlmostEqual(back(0.0), 0.0, places=6)
        self.assertAlmostEqual(back(1.0), 1.0, places=6)
        self.assertEqual(clamp(-0.5), 0.0)
        self.assertEqual(clamp(1.5), 1.0)
        self.assertAlmostEqual(lerp(10.0, 20.0, 0.25), 12.5)
        self.assertAlmostEqual(mod(-0.5, 3.4), 2.9)

    def test_hash01_range(self) -> None:
        for i in range(20):
            val = hash01(float(i))
            self.assertGreaterEqual(val, 0.0)
            self.assertLess(val, 1.0)

    def test_mix_color(self) -> None:
        c = mix_color(QColor(0, 100, 200), QColor(100, 200, 0), 0.5)
        self.assertEqual((c.red(), c.green(), c.blue()), (50, 150, 100))

    def test_blink_at(self) -> None:
        self.assertAlmostEqual(blink_at(0.14), 0.0, places=6)
        self.assertAlmostEqual(blink_at(0.07), 1.0, places=6)
        self.assertAlmostEqual(blink_at(3.4 + 0.07), 1.0, places=6)
        self.assertEqual(blink_at(1.0), 0.0)


if __name__ == "__main__":
    unittest.main()
