import pytest

from reels.config import Settings
from reels.constants.generation import CHILD_ENV_PASSTHROUGH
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


def test_subprocess_environments_carry_only_what_they_need(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("DATABASE_URL", "TELEGRAM_BOT_TOKEN", "APP_ENCRYPTION_KEY", "ANTHROPIC_API_KEY"):
        monkeypatch.setenv(name, "secret")
    monkeypatch.setenv("PATH", "/bin")
    settings = Settings(claude_code_oauth_token="oauth", anthropic_api_key="key")
    agent_env = settings.agent_process_env()
    assert agent_env["CLAUDE_CODE_OAUTH_TOKEN"] == "oauth" and agent_env["PATH"] == "/bin"
    assert set(agent_env) <= {*CHILD_ENV_PASSTHROUGH, "CLAUDE_CODE_OAUTH_TOKEN"}
    assert not (set(settings.render_process_env()) - set(CHILD_ENV_PASSTHROUGH))
    assert "ANTHROPIC_API_KEY" not in settings.render_process_env()
    monkeypatch.delenv("CLAUDE_CODE_OAUTH_TOKEN", raising=False)
    assert Settings(_env_file=None, anthropic_api_key="key").agent_process_env()["ANTHROPIC_API_KEY"] == "key"
