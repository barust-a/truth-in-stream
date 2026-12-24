import asyncio
import json
import unittest

from websockets.asyncio.client import connect
from websockets.exceptions import InvalidStatus

from transcriber.audio_inbox import SECONDS_BETWEEN_BLOCKS
from transcriber.server import listen
from transcriber.session import Caption


def caption(text, *, final):
    return Caption(text, "A", 0, 1000, final)


class ByteCountingSession:
    """Its captions report how much audio it heard."""

    def __init__(self):
        self._heard_bytes = 0

    def hear(self, pcm):
        self._heard_bytes += len(pcm)
        return [caption("brouillon", final=False)]

    def finish(self):
        return [caption(f"{self._heard_bytes} octets", final=True)]


class ByteCountingModels:
    def open_session(self, max_speakers):
        self.max_speakers = max_speakers
        return ByteCountingSession()


class TranscriptionServerTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.models = ByteCountingModels()
        server = await self.enterAsyncContext(listen(self.models, "127.0.0.1", 0))
        self.url = f"ws://127.0.0.1:{server.sockets[0].getsockname()[1]}/"

    async def test_transcribes_all_the_audio_then_closes(self):
        async with connect(self.url) as connection:
            for _ in range(3):
                await connection.send(bytes(100))
            await connection.send("end")
            captions = [json.loads(message) async for message in connection]

        self.assertEqual(
            captions[-1], {"text": "300 octets", "speaker": "A", "start_ms": 0, "end_ms": 1000, "final": True}
        )
        self.assertFalse(captions[0]["final"])

    async def test_ignores_half_a_sample_left_at_the_end(self):
        async with connect(self.url) as connection:
            await connection.send(bytes(101))
            await connection.send("end")
            captions = [json.loads(message) async for message in connection]

        self.assertEqual(captions[-1]["text"], "100 octets")

    async def test_passes_on_the_expected_number_of_speakers(self):
        async with connect(f"{self.url}?max_speakers=4") as connection:
            await connection.send("end")
            await connection.wait_closed()

        self.assertEqual(self.models.max_speakers, 4)

    async def test_survives_a_client_that_leaves_abruptly(self):
        async with connect(self.url) as connection:
            await connection.send(bytes(100))
            connection.transport.abort()

        async with connect(self.url) as next_connection:
            await next_connection.send("end")
            captions = [json.loads(message) async for message in next_connection]

        self.assertEqual(captions[-1]["text"], "0 octets")

    async def test_transcribes_nothing_while_no_audio_arrives(self):
        async with connect(self.url) as connection:
            await connection.send(bytes(100))
            await asyncio.sleep(4 * SECONDS_BETWEEN_BLOCKS)
            await connection.send("end")
            captions = [json.loads(message) async for message in connection]

        self.assertEqual([caption["text"] for caption in captions], ["brouillon", "100 octets"])

    async def test_refuses_browsers(self):
        with self.assertRaises(InvalidStatus):
            await connect(self.url, origin="https://example.com")
