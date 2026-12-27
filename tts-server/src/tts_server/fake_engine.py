"""Deterministic engine for tests: a sine tone, ~0.08 s per character."""

import numpy as np

SAMPLE_RATE = 16000
SECONDS_PER_CHAR = 0.08
TONE_HZ = 220.0


class FakeEngine:
    def __init__(self, voices: list[str] | None = None, emotions: list[str] | None = None):
        self._voices = voices or ["Thara"]
        self._emotions = emotions or ["neutral"]
        self.calls: list[tuple[str, str, str, str | None]] = []

    def load(self) -> None:
        return None

    def synthesize(
        self, text: str, voice: str, emotion: str, style: str | None
    ) -> tuple[np.ndarray, int]:
        self.calls.append((text, voice, emotion, style))
        count = max(1, int(len(text) * SECONDS_PER_CHAR * SAMPLE_RATE))
        t = np.arange(count) / SAMPLE_RATE
        return (0.3 * np.sin(2 * np.pi * TONE_HZ * t)).astype(np.float32), SAMPLE_RATE

    def voices(self) -> list[str]:
        return list(self._voices)

    def emotions(self) -> list[str]:
        return list(self._emotions)
