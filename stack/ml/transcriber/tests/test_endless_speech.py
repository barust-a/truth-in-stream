import unittest

import numpy as np

from transcriber.audio import AudioSpan, sample_count
from transcriber.endless_speech import LONGEST_PIECE_SECONDS, short_pieces

SHORTEST_PIECE_SECONDS = 1


class ShortPiecesTest(unittest.TestCase):
    def test_pieces_cover_the_speech_and_none_is_too_long_or_nearly_empty(self):
        for seconds in np.arange(5.1, 16, 0.1):
            samples = np.random.default_rng(0).random(sample_count(seconds), np.float32)

            pieces = short_pieces(AudioSpan(20, samples))

            np.testing.assert_array_equal(np.concatenate([piece.samples for piece in pieces]), samples)
            durations = [piece.duration_seconds for piece in pieces]
            self.assertLessEqual(max(durations), LONGEST_PIECE_SECONDS)
            self.assertGreaterEqual(min(durations), SHORTEST_PIECE_SECONDS)

    def test_short_speech_stays_whole(self):
        speech = AudioSpan(20, np.ones(sample_count(4), np.float32))

        self.assertEqual(short_pieces(speech), [speech])


if __name__ == "__main__":
    unittest.main()
