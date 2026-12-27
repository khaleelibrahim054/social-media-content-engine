"""Google Cloud Text-to-Speech over REST (no Google SDK). The only file that talks to Google.

Docs: POST {url}/text:synthesize, GET {url}/voices?languageCode=ml-IN; API key in `X-Goog-Api-Key`.
LINEAR16 responses are base64 WAV (with header). Google `ml-IN` voices have no emotion or style
control, so those arguments are accepted and not sent.
"""

import base64

import httpx
import numpy as np

from tts_server.config import Settings
from tts_server.wav import WavFormatError, read_wav

KEY_HEADER = "X-Goog-Api-Key"
ERROR_TEXT_MAX = 300


class GoogleTtsError(RuntimeError):
    pass


class GoogleTtsEngine:
    def __init__(self, settings: Settings, transport: httpx.BaseTransport | None = None):
        self._settings = settings
        self._transport = transport
        self._voice_map = settings.google_voice_map

    def _client(self) -> httpx.Client:
        return httpx.Client(
            base_url=self._settings.google_tts_url.rstrip("/"),
            headers={KEY_HEADER: self._settings.google_tts_api_key},
            timeout=self._settings.google_tts_timeout_sec,
            transport=self._transport,
        )

    def load(self) -> None:
        """Check the key and that every configured voice is mapped to an existing Google voice."""
        if not self._settings.google_tts_api_key:
            raise GoogleTtsError("GOOGLE_TTS_API_KEY is not set")
        unmapped = [v for v in self._settings.voices if v not in self._voice_map]
        if unmapped:
            raise GoogleTtsError(f"no GOOGLE_TTS_VOICE_MAP entry for voice(s) {unmapped}")
        params = {"languageCode": self._settings.google_tts_language}
        data = self._request("GET", "/voices", params=params)
        available = {voice.get("name") for voice in data.get("voices", [])}
        missing = sorted(set(self._voice_map.values()) - available)
        if missing:
            raise GoogleTtsError(
                f"Google has no {self._settings.google_tts_language} voice(s) {missing}; "
                f"available: {sorted(n for n in available if n)}"
            )

    def synthesize(
        self, text: str, voice: str, emotion: str, style: str | None
    ) -> tuple[np.ndarray, int]:
        name = self._voice_map.get(voice)
        if name is None:
            raise GoogleTtsError(f"no GOOGLE_TTS_VOICE_MAP entry for voice '{voice}'")
        payload = {
            "input": {"text": text},
            "voice": {"languageCode": self._settings.google_tts_language, "name": name},
            "audioConfig": {
                "audioEncoding": "LINEAR16",
                "sampleRateHertz": self._settings.google_tts_sample_rate,
            },
        }
        data = self._request("POST", "/text:synthesize", json=payload)
        content = data.get("audioContent")
        if not content:
            raise GoogleTtsError("Google returned no audio")
        try:
            return read_wav(base64.b64decode(content))
        except (WavFormatError, ValueError) as exc:
            raise GoogleTtsError(f"cannot decode Google audio: {exc}") from exc

    def _request(self, method: str, path: str, **kwargs: object) -> dict:
        try:
            with self._client() as client:
                response = client.request(method, path, **kwargs)  # type: ignore[arg-type]
        except httpx.HTTPError as exc:
            raise GoogleTtsError(f"Google TTS not reachable: {exc!r}") from exc
        if response.status_code != 200:
            raise GoogleTtsError(
                f"Google TTS answered {response.status_code}: {response.text[:ERROR_TEXT_MAX]}"
            )
        return response.json()

    def voices(self) -> list[str]:
        return self._settings.voices

    def emotions(self) -> list[str]:
        return self._settings.emotions
