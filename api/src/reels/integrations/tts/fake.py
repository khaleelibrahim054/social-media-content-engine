import hashlib
import io
import math
import struct
import wave

RATE = 22050


class FakeTts:
    """Deterministic sine-tone WAV whose length follows the text length."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, str, str, str | None]] = []

    async def synthesize(self, text: str, voice: str, emotion: str, style: str | None) -> bytes:
        self.calls.append((text, voice, emotion, style))
        seconds = max(0.3, 0.08 * len(text))
        freq = 200 + int(hashlib.sha256(emotion.encode()).hexdigest(), 16) % 300
        frames = int(seconds * RATE)
        samples = (int(8000 * math.sin(2 * math.pi * freq * n / RATE)) for n in range(frames))
        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes(b"".join(struct.pack("<h", s) for s in samples))
        return buf.getvalue()
