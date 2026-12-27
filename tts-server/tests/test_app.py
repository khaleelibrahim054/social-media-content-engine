import io
import sys
import types
import wave

import numpy as np
import pytest
from fastapi.testclient import TestClient

from tts_server.app import create_app
from tts_server.config import Settings
from tts_server.fake_engine import FakeEngine

SETTINGS = Settings(
    _env_file=None,
    tts_voices="Thara",
    tts_emotions="neutral,happy",
    tts_styles="news",
    max_text_chars=50,
)


def body(**kw):
    return {"text": "hello", "voice": "Thara", "emotion": "happy", "style": None} | kw


def test_health_and_voices_fake() -> None:
    with TestClient(create_app(SETTINGS, FakeEngine())) as c:
        assert c.get("/health").json() == {
            "status": "ok",
            "provider": "mozhi",
            "model_loaded": True,
            "backend": "onnx",
        }
        assert c.get("/voices").json() == {
            "voices": ["Thara"],
            "emotions": ["neutral", "happy"],
            "styles": ["news"],
        }


def test_synthesize_returns_wav_and_normalises() -> None:
    engine = FakeEngine()
    with TestClient(create_app(SETTINGS, engine)) as c:
        r = c.post("/synthesize", json=body(text="150", style="news"))
    assert r.status_code == 200
    assert r.headers["content-type"] == "audio/wav"
    with wave.open(io.BytesIO(r.content)) as w:
        assert w.getframerate() == 16000 and w.getnframes() > 0
    assert engine.calls == [("നൂറ്റമ്പത്", "Thara", "happy", "news")]


@pytest.mark.parametrize(
    ("override", "fragment"),
    [
        ({"voice": "Nope"}, "unknown voice"),
        ({"emotion": "bored"}, "unknown emotion"),
        ({"style": "rap"}, "unknown style"),
        ({"text": "   "}, "empty"),
        ({"text": "x" * 51}, "longer than 50"),
    ],
)
def test_validation_errors(override, fragment) -> None:
    with TestClient(create_app(SETTINGS, FakeEngine())) as c:
        r = c.post("/synthesize", json=body(**override))
    assert r.status_code == 422
    assert fragment in r.json()["detail"]


def test_missing_field_is_422() -> None:
    with TestClient(create_app(SETTINGS, FakeEngine())) as c:
        assert c.post("/synthesize", json={"text": "a"}).status_code == 422


def _mock_mozhi(monkeypatch, fail: bool = False):
    calls = {}

    class FakeONNX:
        @classmethod
        def from_pretrained(cls, path):
            if fail:
                raise OSError("no model files")
            calls["dir"] = path
            return cls()

        def __call__(self, text, voice, emotion):
            calls["args"] = (text, voice, emotion)
            return np.zeros(1600, dtype=np.float32), 24000

    module = types.ModuleType("mozhi_tts")
    module.MozhiONNX = FakeONNX
    monkeypatch.setitem(sys.modules, "mozhi_tts", module)
    return calls


def test_mozhi_adapter_mocked(monkeypatch) -> None:
    calls = _mock_mozhi(monkeypatch)
    settings = SETTINGS.model_copy(update={"mozhi_model_dir": "/m"})
    with TestClient(create_app(settings)) as c:
        assert c.get("/health").json()["model_loaded"] is True
        r = c.post("/synthesize", json=body(text="25"))
    assert r.status_code == 200
    assert calls["dir"] == "/m"
    assert calls["args"] == ("ഇരുപത്തിയഞ്ച്", "Thara", "happy")
    with wave.open(io.BytesIO(r.content)) as w:
        assert w.getframerate() == 24000


def test_health_503_when_load_fails(monkeypatch) -> None:
    _mock_mozhi(monkeypatch, fail=True)
    with TestClient(create_app(SETTINGS)) as c:
        r = c.get("/health")
        assert r.status_code == 503
        assert r.json()["model_loaded"] is False
        assert "no model files" in r.json()["error"]
        assert c.post("/synthesize", json=body()).status_code == 503


def test_health_503_when_package_missing(monkeypatch) -> None:
    monkeypatch.setitem(sys.modules, "mozhi_tts", None)
    with TestClient(create_app(SETTINGS)) as c:
        assert c.get("/health").status_code == 503


def test_settings_defaults() -> None:
    s = Settings(_env_file=None)
    assert s.tts_provider == "mozhi"
    assert s.mozhi_backend == "onnx"
    assert s.google_voice_map == {"Thara": "ml-IN-Wavenet-A"}
    assert s.voices == ["Thara"]
    assert s.emotions == ["neutral", "happy", "sad", "angry"]
    assert s.max_text_chars == 600
