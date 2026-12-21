from typing import Protocol


class TtsClient(Protocol):
    async def synthesize(self, text: str, voice: str, emotion: str, style: str | None) -> bytes: ...
