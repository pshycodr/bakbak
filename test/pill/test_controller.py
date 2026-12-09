import unittest

from ui.pill.controller import PillController
from ui.pill.states.base import StateId


class ControllerTests(unittest.TestCase):
    def test_cut_from_invocation_and_slide_between_other_states(self) -> None:
        now = 0.0
        ctrl = PillController(now_fn=lambda: now)
        ctrl.show(StateId.INVOCATION)
        self.assertEqual(ctrl.current_state_id, StateId.INVOCATION)
        self.assertFalse(ctrl.is_transitioning)

        now = 0.5
        ctrl.show(StateId.LISTENING)
        self.assertEqual(ctrl.current_state_id, StateId.LISTENING)
        self.assertFalse(ctrl.is_transitioning)

        now = 1.0
        now = 1.4
        ctrl.show(StateId.CLEANING)
        self.assertTrue(ctrl.is_transitioning)

        now = 1.45
        ctrl.advance(now)
        self.assertFalse(ctrl.is_transitioning)
        self.assertEqual(ctrl.current_state_id, StateId.CLEANING)

    def test_coalescing_drops_intermediate_looping_but_keeps_terminal(self) -> None:
        now = 0.0
        ctrl = PillController(now_fn=lambda: now)
        ctrl.show(StateId.LISTENING)
        now = 0.5
        now = 1.4
        ctrl.show(StateId.CLEANING)
        self.assertTrue(ctrl.is_transitioning)

        ctrl.show(StateId.TRANSCRIBING)
        ctrl.show(StateId.FORMATTING)
        ctrl.show(StateId.DONE)

        queued_ids = [item.state_id for item in ctrl._queue]
        self.assertEqual(queued_ids, [StateId.FORMATTING, StateId.DONE])

    def test_new_invocation_resets_and_same_state_updates_progress(self) -> None:
        now = 0.0
        ctrl = PillController(now_fn=lambda: now)
        ctrl.show(StateId.LISTENING)
        now = 0.5
        ctrl.show(StateId.LOADING, progress=0.2)
        now = 1.0
        ctrl.advance(now)
        self.assertFalse(ctrl.is_transitioning)
        self.assertEqual(ctrl.current_state_id, StateId.LOADING)

        ctrl.show(StateId.LOADING, progress=0.75)
        self.assertFalse(ctrl.is_transitioning)
        self.assertEqual(ctrl._progress, 0.75)

        now = 1.4
        ctrl.show(StateId.CLEANING)
        self.assertTrue(ctrl.is_transitioning)
        ctrl.show(StateId.INVOCATION)
        self.assertFalse(ctrl.is_transitioning)
        self.assertEqual(ctrl.current_state_id, StateId.INVOCATION)


if __name__ == "__main__":
    unittest.main()
