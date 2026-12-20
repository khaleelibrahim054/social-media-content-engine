import pytest

from reels.config import Settings
from reels.enums.app_env import AppEnv
from reels.enums.integration_mode import IntegrationMode

MODE_KEYS = ("AGENT_MODE", "TTS_MODE", "RENDERER_MODE", "TELEGRAM_MODE", "INSTAGRAM_MODE", "STORAGE_MODE")


def test_defaults_are_fake_and_local(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in ("APP_ENV", *MODE_KEYS):
        monkeypatch.delenv(key, raising=False)
    cfg = Settings(_env_file=None)
    assert cfg.app_env is AppEnv.LOCAL
    assert not cfg.is_server
    modes = [cfg.agent_mode, cfg.tts_mode, cfg.renderer_mode, cfg.telegram_mode]
    modes += [cfg.instagram_mode, cfg.storage_mode]
    assert all(m is IntegrationMode.FAKE for m in modes)


def test_production_is_a_server() -> None:
    assert Settings(_env_file=None, app_env=AppEnv.PRODUCTION).is_server
