import io
import wave

from reels.integrations.tts.fake import FakeTts


def _info(data: bytes) -> tuple[int, int, int, float]:
    with wave.open(io.BytesIO(data)) as w:
        return w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes() / w.getframerate()


async def test_wav_duration_follows_text() -> None:
    tts = FakeTts()
    ch, width, rate, dur = _info(await tts.synthesize("x" * 50, "v", "neutral", None))
    assert (ch, width, rate) == (1, 2, 22050)
    assert abs(dur - 4.0) < 0.01
    assert tts.calls == [("x" * 50, "v", "neutral", None)]


async def test_minimum_duration_and_determinism() -> None:
    tts = FakeTts()
    a = await tts.synthesize("a", "v", "happy", None)
    assert abs(_info(a)[3] - 0.3) < 0.01
    assert a == await tts.synthesize("a", "v", "happy", None)
