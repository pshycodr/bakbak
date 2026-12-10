import unittest

from ui.pill.typewriter import TypewriterBuffer


class TypewriterTests(unittest.TestCase):
    def test_reveals_character_by_character(self) -> None:
        buf = TypewriterBuffer()
        self.assertTrue(buf.set_target("Hello"))
        self.assertEqual(buf.visible, "")

        revealed = []
        while buf.step():
            revealed.append(buf.visible)
        revealed.append(buf.visible)
        self.assertEqual(revealed, ["H", "He", "Hel", "Hell", "Hello"])

    def test_preserves_common_prefix_on_extension_and_revision(self) -> None:
        buf = TypewriterBuffer()
        buf.set_target("Hello wor")
        for _ in range(7):
            buf.step()
        self.assertEqual(buf.visible, "Hello w")

        self.assertTrue(buf.set_target("Hello world"))
        self.assertEqual(buf.visible, "Hello w")

        self.assertTrue(buf.set_target("Hello there"))
        self.assertEqual(buf.visible, "Hello ")

    def test_reset_clears_state(self) -> None:
        buf = TypewriterBuffer()
        buf.set_target("Testing")
        buf.step()
        buf.reset()
        self.assertEqual(buf.visible, "")
        self.assertFalse(buf.step())


if __name__ == "__main__":
    unittest.main()
