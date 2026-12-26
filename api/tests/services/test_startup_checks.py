import pytest

from reels.config import Settings
from reels.container import Container
from reels.enums.app_env import AppEnv
from reels.enums.integration_mode import IntegrationMode
from reels.startup_checks import StartupError, ensure_startup_ok, startup_problems

GOOD_SERVER = {
    "app_env": AppEnv.PRODUCTION,
    "app_secret_key": "s3cr3t-value-9f8a7b",
    "app_encryption_key": "pJ9vQ0yq0yXQmZ3m0k2cV8mVbK2nWk4n3q8Uq3m0b1A=",
    "public_base_url": "https://reels.khaleel.app",
}


def test_production_with_fake_modes_refuses_to_start() -> None:
    settings = Settings(**GOOD_SERVER)  # type: ignore[arg-type]
    with pytest.raises(StartupError) as error:
        ensure_startup_ok(settings)
    assert "AGENT_MODE is Fake on a server" in str(error.value)
    assert len([p for p in startup_problems(settings) if "Fake" in p]) == 6


def test_container_refuses_to_build_on_a_server_with_fakes() -> None:
    with pytest.raises(StartupError):
        Container(Settings(**GOOD_SERVER), clock=None)  # type: ignore[arg-type,call-overload]


def test_placeholder_secrets_and_localhost_are_refused() -> None:
    off = {
        f"{n}_mode": IntegrationMode.OFF
        for n in ("agent", "tts", "renderer", "telegram", "instagram", "storage")
    }
    settings = Settings(app_env=AppEnv.STAGING, app_secret_key="change-me", app_encryption_key="", **off)  # type: ignore[arg-type]
    problems = " ".join(startup_problems(settings))
    assert "APP_SECRET_KEY" in problems and "APP_ENCRYPTION_KEY" in problems and "localhost" in problems


def test_a_clean_server_config_passes() -> None:
    off = {
        f"{n}_mode": IntegrationMode.OFF
        for n in ("agent", "tts", "renderer", "telegram", "instagram", "storage")
    }
    assert startup_problems(Settings(**GOOD_SERVER, **off)) == []  # type: ignore[arg-type]


def test_live_modes_need_their_secrets_even_locally() -> None:
    settings = Settings(
        _env_file=None,
        app_env=AppEnv.LOCAL,
        agent_mode=IntegrationMode.LIVE,
        telegram_mode=IntegrationMode.LIVE,
        anthropic_api_key="",
        claude_code_oauth_token="",
        telegram_bot_token="",
    )
    problems = " ".join(startup_problems(settings))
    assert "AGENT_MODE is Live" in problems and "TELEGRAM_BOT_TOKEN" in problems


def test_fake_is_fine_locally() -> None:
    assert startup_problems(Settings(app_env=AppEnv.TESTING)) == []


def test_allowed_chat_ids_must_be_numbers(settings) -> None:  # type: ignore[no-untyped-def]
    from reels.startup_checks import startup_problems

    bad = settings.model_copy(update={"telegram_allowed_chat_ids": "123, abc"})
    assert any("TELEGRAM_ALLOWED_CHAT_IDS" in p for p in startup_problems(bad))
    good = settings.model_copy(update={"telegram_allowed_chat_ids": "123, -1001"})
    assert not any("TELEGRAM_ALLOWED_CHAT_IDS" in p for p in startup_problems(good))
    assert good.allowed_chat_ids() == frozenset({123, -1001})


def test_live_instagram_needs_the_encryption_key_and_local_storage_needs_the_signing_secret() -> None:
    settings = Settings(
        _env_file=None,
        app_env=AppEnv.LOCAL,
        instagram_mode=IntegrationMode.LIVE,
        storage_mode=IntegrationMode.LIVE,
        app_encryption_key="",
        app_secret_key="",
    )
    problems = " ".join(startup_problems(settings))
    assert "APP_ENCRYPTION_KEY" in problems and "APP_SECRET_KEY" in problems


def test_live_clients_are_built_without_calling_out(tmp_path) -> None:  # type: ignore[no-untyped-def]
    from cryptography.fernet import Fernet

    from reels.clock import SystemClock
    from reels.enums.storage_backend import StorageBackend
    from reels.integrations.instagram.live import LiveInstagram
    from reels.integrations.storage.live import LiveStorage
    from reels.integrations.storage.s3 import S3Storage

    base = {
        "_env_file": None,
        "app_env": AppEnv.LOCAL,
        "instagram_mode": IntegrationMode.LIVE,
        "storage_mode": IntegrationMode.LIVE,
        "app_encryption_key": Fernet.generate_key().decode(),
        "app_secret_key": "signing-secret",
        "storage_dir": str(tmp_path),
    }
    local = Container(Settings(**base), SystemClock())  # type: ignore[arg-type]
    assert isinstance(local.instagram, LiveInstagram) and isinstance(local.storage, LiveStorage)
    s3 = Container(
        Settings(  # type: ignore[arg-type]
            **base,
            storage_backend=StorageBackend.S3,
            s3_bucket="b",
            s3_region="eu-west-1",
            aws_access_key_id="AKIATEST",
            aws_secret_access_key="secret",
        ),
        SystemClock(),
    )
    assert isinstance(s3.storage, S3Storage)
