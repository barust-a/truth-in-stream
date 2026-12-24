"""Finds where to cut the speech of someone who does not pause.

After 15 s without a pause, speech is cut at its quietest instant between 12 and
14 s, which ends the caption. The recognizer hears even shorter pieces: in long
ones it drifts from French into English. A later cut could leave a near silence,
for which it invents words.
"""

import numpy as np

from transcriber.audio import AudioSpan, sample_count

LONGEST_SPEECH_SECONDS = 15
EARLIEST_CUT_SECONDS = 12
LATEST_CUT_SECONDS = 14
LONGEST_PIECE_SECONDS = 5
EARLIEST_PIECE_CUT_SECONDS = 3
LATEST_PIECE_CUT_SECONDS = 4
QUIET_INSTANT_SECONDS = 0.1


def is_too_long(speech: AudioSpan) -> bool:
    return speech.duration_seconds >= LONGEST_SPEECH_SECONDS


def short_pieces(speech: AudioSpan) -> list[AudioSpan]:
    """Cuts speech into pieces short enough for the recognizer, losing no audio."""
    pieces = []
    while speech.duration_seconds > LONGEST_PIECE_SECONDS:
        cut = _quietest_position(speech, EARLIEST_PIECE_CUT_SECONDS, LATEST_PIECE_CUT_SECONDS)
        piece, speech = speech.split_at([cut])
        pieces.append(piece)
    return [*pieces, speech]


def end_of_caption(speech: AudioSpan) -> int:
    """Returns the position where speech that is too long should be cut."""
    return _quietest_position(speech, EARLIEST_CUT_SECONDS, LATEST_CUT_SECONDS)


def _quietest_position(speech: AudioSpan, earliest_seconds: float, latest_seconds: float) -> int:
    """Returns the middle of the quietest instant between two times."""
    instant_length = sample_count(QUIET_INSTANT_SECONDS)
    instant_starts = range(sample_count(earliest_seconds), sample_count(latest_seconds), instant_length)
    loudness = [np.square(speech.samples[start : start + instant_length]).mean() for start in instant_starts]
    return instant_starts[np.argmin(loudness)] + instant_length // 2
