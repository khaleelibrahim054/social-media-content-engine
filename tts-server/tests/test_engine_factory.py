import sys

from tts_server.config import Settings
from tts_server.engine_factory import build_engine


def test_google_never_imports_mozhi(monkeypatch) -> None:
    for name in ("tts_server.mozhi_adapter", "mozhi_tts"):
        monkeypatch.delitem(sys.modules, name, raising=False)
    engine = build_engine(Settings(_env_file=None, tts_provider="google"))
    assert type(engine).__name__ == "GoogleTtsEngine"
    assert "tts_server.mozhi_adapter" not in sys.modules
    assert "mozhi_tts" not in sys.modules


def test_mozhi_is_the_default() -> None:
    assert type(build_engine(Settings(_env_file=None))).__name__ == "MozhiEngine"
