import httpx

from reels.constants.limits import ERROR_TEXT_MAX_LENGTH
from reels.integrations.errors import IntegrationError


class LiveTts:
    """HTTP client of `tts-server` (`POST /synthesize` → WAV)."""

    def __init__(
        self, base_url: str, timeout_sec: int, transport: httpx.AsyncBaseTransport | None = None
    ) -> None:
        self._url = base_url.rstrip("/")
        self._timeout = timeout_sec
        self._transport = transport

    async def synthesize(self, text: str, voice: str, emotion: str, style: str | None) -> bytes:
        payload = {"text": text, "voice": voice, "emotion": emotion, "style": style}
        try:
            async with httpx.AsyncClient(timeout=self._timeout, transport=self._transport) as client:
                response = await client.post(f"{self._url}/synthesize", json=payload)
        except httpx.HTTPError as error:
            raise IntegrationError(f"tts-server is not reachable: {error!r}") from error
        if response.status_code != 200:
            raise IntegrationError(
                f"tts-server answered {response.status_code}: {response.text[:ERROR_TEXT_MAX_LENGTH]}"
            )
        if not response.content:
            raise IntegrationError("tts-server returned no audio")
        return response.content
