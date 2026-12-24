"""The speech engine contract."""

from typing import Protocol

import numpy as np


class SpeechEngine(Protocol):
    def synthesize(
        self, text: str, voice: str, emotion: str, style: str | None
    ) -> tuple[np.ndarray, int]:
        """Return mono float samples in [-1, 1] and the sample rate."""
        ...

    def voices(self) -> list[str]: ...

    def emotions(self) -> list[str]: ...
