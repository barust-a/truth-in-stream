# Local transcriber

Speech-to-text that runs on this machine, on the CPU, without any account. It
replaces AssemblyAI for live streams and imported videos alike.

## Use it

From the repository root:

    make up-local-transcription

The first run downloads about 550 MB of models into the Docker image. To make it
permanent, see `TRANSCRIPTION_LOCAL_URL` in `.env.example`.

## How it works

One WebSocket connection is one session. Audio goes through four steps:

    audio -> UtteranceSplitter   cuts at the pauses (Silero)
          -> SpeakerSeparator    cuts where the voice changes (pyannote)
          -> SpeechRecognizer    writes the words, 5 s at a time (Parakeet)
          -> KnownVoices         says which speaker it was (WeSpeaker)
          -> captions

While someone is speaking, the unfinished utterance is transcribed as a draft.

The client sends 16 kHz mono 16-bit PCM as binary messages, then the text message
`end`. The server answers with one JSON object per caption, and closes after the
last one:

    {"text": "Le chômage baisse.", "speaker": "A", "start_ms": 400, "end_ms": 1900, "final": true}

A draft has `"final": false` and no speaker; the next caption replaces it. If the
finished utterance holds no words, no final caption follows its draft.
`?max_speakers=4` caps how many voices a session may label.

## Why these models

Compared on 40 sentences of the FLEURS French test set, 4 cloud CPU cores:

| Model | Wrong words | Computing time per second of audio |
|---|---|---|
| Parakeet TDT 0.6B v3, int8 | 5.7 % | 0.06 s |
| Whisper large-v3-turbo, int8 | 7.2 % | 0.28 s |

A live session costs about ten times more than this single pass, because the
unfinished utterance is transcribed again every half second. A busy machine
makes fewer drafts rather than fall behind.

Parakeet also times what it hears, and is fast enough without a GPU,
which Docker cannot reach on a Mac.

A separate service rather than a library inside the backend, unlike the small
local classifiers: the models take 1.2 GB of memory and native libraries, and the
backend already talks to its transcriber over a WebSocket.

## Limits

- On 16 minutes of the 2022 Macron - Le Pen debate, 13 % of the words differ from
  YouTube's automatic subtitles, themselves imperfect. Two people talking at the
  same time are not transcribed separately.
- Nearly inaudible speech is taken for silence.
- A new speaker whose first reply lasts under 1.5 s stays without a label until
  they speak longer: so short, a known voice often sounds like a new one.
  As with AssemblyAI, the backend attaches words without a label to the
  neighbouring speaker.
- The language is detected, not imposed, and the model drifts into English in long
  extracts. So it hears 5 s at a time at most: on the same debate, captions holding
  English words went from 50 % of the speaking time to 6 %. A very short extract, or
  a draft, may still come out in English.

## Test it

    make transcriber-check   # everything, on real voices, in Docker

Without Docker or the models, from this directory, the logic alone:

    pip install . && python -m unittest discover -s tests

## Model licenses

Parakeet and WeSpeaker: CC-BY-4.0. Silero and pyannote segmentation: MIT.
