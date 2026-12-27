import base64
import json

import httpx
import numpy as np
import pytest
import respx
from fastapi.testclient import TestClient

from tts_server.app import create_app
from tts_server.config import Settings
from tts_server.google_engine import GoogleTtsEngine, GoogleTtsError
from tts_server.wav import encode_wav

URL = "https://tts.test/v1"
SETTINGS = Settings(
    _env_file=None,
    tts_provider="google",
    google_tts_api_key="[Claude QA] key",
    google_tts_url=URL,
    google_tts_voice_map="Thara=ml-IN-Wavenet-A",
    tts_voices="Thara",
    tts_emotions="neutral,happy",
)
VOICES = {"voices": [{"name": "ml-IN-Wavenet-A"}, {"name": "ml-IN-Wavenet-B"}]}


def _audio() -> dict:
    wav = encode_wav(np.zeros(2400, dtype=np.float32), 24000)
    return {"audioContent": base64.b64encode(wav).decode()}


@respx.mock
def test_load_checks_key_and_voices() -> None:
    route = respx.get(f"{URL}/voices").mock(return_value=httpx.Response(200, json=VOICES))
    GoogleTtsEngine(SETTINGS).load()
    request = route.calls.last.request
    assert request.url.params["languageCode"] == "ml-IN"
    assert request.headers["X-Goog-Api-Key"] == "[Claude QA] key"
    assert "key=" not in str(request.url)


@respx.mock
def test_load_fails_on_unknown_google_voice() -> None:
    respx.get(f"{URL}/voices").mock(return_value=httpx.Response(200, json={"voices": []}))
    with pytest.raises(GoogleTtsError, match="ml-IN-Wavenet-A"):
        GoogleTtsEngine(SETTINGS).load()


@respx.mock
def test_load_fails_on_bad_key() -> None:
    respx.get(f"{URL}/voices").mock(return_value=httpx.Response(403, text="API key not valid"))
    with pytest.raises(GoogleTtsError, match="403"):
        GoogleTtsEngine(SETTINGS).load()


def test_load_fails_without_key_or_mapping() -> None:
    with pytest.raises(GoogleTtsError, match="GOOGLE_TTS_CREDENTIALS_FILE or GOOGLE_TTS_API_KEY"):
        GoogleTtsEngine(SETTINGS.model_copy(update={"google_tts_api_key": ""})).load()
    unmapped = SETTINGS.model_copy(update={"tts_voices": "Thara,Mira"})
    with pytest.raises(GoogleTtsError, match="Mira"):
        GoogleTtsEngine(unmapped).load()


@respx.mock
def test_synthesize_maps_voice_and_decodes_wav() -> None:
    route = respx.post(f"{URL}/text:synthesize").mock(
        return_value=httpx.Response(200, json=_audio())
    )
    samples, rate = GoogleTtsEngine(SETTINGS).synthesize("നമസ്കാരം", "Thara", "happy", "news")
    assert rate == 24000 and len(samples) == 2400
    sent = json.loads(route.calls.last.request.content)
    assert sent == {
        "input": {"text": "നമസ്കാരം"},
        "voice": {"languageCode": "ml-IN", "name": "ml-IN-Wavenet-A"},
        "audioConfig": {"audioEncoding": "LINEAR16", "sampleRateHertz": 24000},
    }


@respx.mock
def test_synthesize_error_is_raised() -> None:
    respx.post(f"{URL}/text:synthesize").mock(return_value=httpx.Response(500, text="boom"))
    with pytest.raises(GoogleTtsError, match="500"):
        GoogleTtsEngine(SETTINGS).synthesize("a", "Thara", "neutral", None)


@respx.mock
def test_app_with_google_provider() -> None:
    respx.get(f"{URL}/voices").mock(return_value=httpx.Response(200, json=VOICES))
    respx.post(f"{URL}/text:synthesize").mock(return_value=httpx.Response(200, json=_audio()))
    with TestClient(create_app(SETTINGS)) as c:
        assert c.get("/health").json() == {
            "status": "ok",
            "provider": "google",
            "model_loaded": True,
        }
        r = c.post("/synthesize", json={"text": "25", "voice": "Thara", "emotion": "happy"})
    assert r.status_code == 200 and r.headers["content-type"] == "audio/wav"


@respx.mock
def test_service_account_token_is_sent_as_bearer() -> None:
    route = respx.get(f"{URL}/voices").mock(return_value=httpx.Response(200, json=VOICES))
    no_key = SETTINGS.model_copy(update={"google_tts_api_key": ""})
    GoogleTtsEngine(no_key, token_provider=lambda: "[Claude QA] token").load()
    headers = route.calls.last.request.headers
    assert headers["Authorization"] == "Bearer [Claude QA] token"
    assert "X-Goog-Api-Key" not in headers


def test_missing_credentials_file_is_reported(tmp_path) -> None:
    settings = SETTINGS.model_copy(
        update={"google_tts_api_key": "", "google_tts_credentials_file": str(tmp_path / "no.json")}
    )
    with pytest.raises(GoogleTtsError, match="not found"):
        GoogleTtsEngine(settings).load()


def test_bad_credentials_file_is_reported(tmp_path) -> None:
    bad = tmp_path / "sa.json"
    bad.write_text("{}")
    settings = SETTINGS.model_copy(
        update={"google_tts_api_key": "", "google_tts_credentials_file": str(bad)}
    )
    with pytest.raises(GoogleTtsError, match="service account file"):
        GoogleTtsEngine(settings).load()
