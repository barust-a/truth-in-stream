"""Turns audio into text."""

from dataclasses import dataclass
from functools import reduce

import numpy as np
import sherpa_onnx

from transcriber.audio import SAMPLE_RATE, AudioSpan, silence
from transcriber.endless_speech import short_pieces

SILENCE_BEFORE_SECOND_ATTEMPT_SECONDS = 0.5


@dataclass(frozen=True)
class Transcript:
    """What was said, from the start of the first word to the end of the last one."""

    text: str
    start_seconds: float
    end_seconds: float

    @property
    def duration_seconds(self) -> float:
        return self.end_seconds - self.start_seconds


class SpeechRecognizer:
    def __init__(self, speech_model: sherpa_onnx.OfflineRecognizer) -> None:
        self._speech_model = speech_model

    def transcribe(self, speech: AudioSpan) -> Transcript | None:
        """Returns what is said, or None if there are no words."""
        transcripts = [self._transcribe_piece(piece) for piece in short_pieces(speech)]
        spoken = [transcript for transcript in transcripts if transcript]
        return reduce(_joined, spoken) if spoken else None

    def _transcribe_piece(self, speech: AudioSpan) -> Transcript | None:
        """Tries twice, because the model sometimes finds nothing in clear speech that starts mid-word.

        A second attempt, after a short silence, recovers it. Adding that silence
        from the start would lose more speech than it saves.
        """
        return self._recognize(speech) or self._recognize(speech, SILENCE_BEFORE_SECOND_ATTEMPT_SECONDS)

    def _recognize(self, speech: AudioSpan, added_silence_seconds: float = 0) -> Transcript | None:
        stream = self._speech_model.create_stream()
        stream.accept_waveform(SAMPLE_RATE, np.concatenate([silence(added_silence_seconds), speech.samples]))
        self._speech_model.decode_stream(stream)
        result = stream.result
        text = result.text.strip()
        if not text:
            return None
        # The model may place a word slightly outside the speech, for example in the added silence.
        audio_start_seconds = speech.start_seconds - added_silence_seconds
        return Transcript(
            text,
            start_seconds=speech.closest_instant(audio_start_seconds + result.timestamps[0]),
            end_seconds=speech.closest_instant(audio_start_seconds + result.timestamps[-1] + result.durations[-1]),
        )


def _joined(first: Transcript, second: Transcript) -> Transcript:
    """Joins two pieces of the same speech.

    The model ends most pieces with a full stop. A lowercase letter after it
    shows that the sentence goes on.
    """
    text = first.text.rstrip(".") if second.text[0].islower() else first.text
    return Transcript(f"{text} {second.text}", first.start_seconds, second.end_seconds)
