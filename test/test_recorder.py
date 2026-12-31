import unittest
from unittest.mock import MagicMock, patch

import numpy as np

from audio.recorder import Recorder


class RecorderTests(unittest.TestCase):
    def test_start_closes_stream_when_stream_start_raises(self) -> None:
        fake_stream = MagicMock()
        fake_stream.start.side_effect = OSError("device busy")
        recorder = Recorder()
        with (
            patch("audio.recorder.sd.InputStream", return_value=fake_stream),
            self.assertRaises(OSError),
        ):
            recorder.start()
        fake_stream.close.assert_called_once_with()
        self.assertIsNone(recorder._stream)

    def test_read_since_returns_only_requested_tail_chunks(self) -> None:
        recorder = Recorder()
        chunks = [
            np.arange(0, 100, dtype=np.float32),
            np.arange(100, 200, dtype=np.float32),
            np.arange(200, 300, dtype=np.float32),
        ]
        recorder._chunks = chunks
        recorder._total_samples = 300

        with patch("audio.recorder.np.concatenate", wraps=np.concatenate) as concat_spy:
            tail, total = recorder.read_since(250)
        self.assertEqual(total, 300)
        np.testing.assert_array_equal(tail, np.arange(250, 300, dtype=np.float32))
        called_chunks = concat_spy.call_args.args[0]
        self.assertEqual(len(called_chunks), 1)

        mid_tail, mid_total = recorder.read_since(150)
        self.assertEqual(mid_total, 300)
        np.testing.assert_array_equal(mid_tail, np.arange(150, 300, dtype=np.float32))

        full_tail, full_total = recorder.read_since(-10)
        self.assertEqual(full_total, 300)
        np.testing.assert_array_equal(full_tail, np.arange(0, 300, dtype=np.float32))

        empty_tail, empty_total = recorder.read_since(300)
        self.assertEqual(empty_total, 300)
        self.assertEqual(empty_tail.size, 0)

    def test_start_session_shows_mic_error_on_portaudio_error(self) -> None:
        from app import LiveApp
        from system.portaudio import sd

        app = LiveApp.__new__(LiveApp)
        app._session = None
        app._recorder = MagicMock()
        app._recorder.start.side_effect = sd.PortAudioError("No input device")
        app._bubble = MagicMock()
        app.level_received = MagicMock()

        started = app._start_session()

        self.assertFalse(started)
        app._bubble.show_error.assert_called_once_with("Mic error")
