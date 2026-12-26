import os
from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import httpx
import pytest
from cryptography.fernet import Fernet
from fastapi import FastAPI

from reels.config import Settings
from reels.container import Container
from reels.enums.app_env import AppEnv
from reels.main import create_app
from tests.support.database import drop_database, prepare_test_database, truncate_all
from tests.support.fixed_clock import FixedClock


@pytest.fixture(scope="session")
def settings(tmp_path_factory: pytest.TempPathFactory) -> Settings:
    cfg = Settings(
        app_env=AppEnv.TESTING,
        argon2_time_cost=1,
        argon2_memory_kib=8,
        argon2_parallelism=1,
        app_secret_key="test-signing-secret",
        app_encryption_key=Fernet.generate_key().decode(),
        work_dir=str(tmp_path_factory.mktemp("work")),
        studio_dir=str(Path(__file__).resolve().parents[2] / "studio"),
        fake_render_size_divisor=4,
    )
    # One database per pytest process: concurrent runs must not truncate each other's data.
    cfg.test_database_url = f"{cfg.test_database_url}_{os.getpid()}"
    cfg.database_url = cfg.test_database_url
    return cfg


@pytest.fixture(scope="session", autouse=True)
def _migrated_database(settings: Settings) -> Iterator[None]:
    prepare_test_database(settings.test_database_url)
    yield
    drop_database(settings.test_database_url)


DATABASE_FIXTURES = {"container", "app", "client", "settings", "cli_settings"}


@pytest.fixture(autouse=True)
async def _empty_database(request: pytest.FixtureRequest, settings: Settings) -> None:
    """Tests that use the database start from an empty one; pure tests skip the cost."""
    if DATABASE_FIXTURES & set(request.fixturenames):
        await truncate_all(settings.test_database_url)


@pytest.fixture
def clock() -> FixedClock:
    return FixedClock()


@pytest.fixture
async def app(settings: Settings, clock: FixedClock) -> AsyncIterator[FastAPI]:
    application = create_app(settings, clock)
    await application.state.container.role_service().ensure_system_roles()
    yield application
    await application.state.container.close()


@pytest.fixture
def container(app: FastAPI) -> Container:
    container: Container = app.state.container
    return container


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    # https: the session cookie is Secure, so the test client must talk https to receive it back.
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="https://test") as http:
        yield http
