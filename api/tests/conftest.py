from collections.abc import AsyncIterator

import httpx
import pytest
from fastapi import FastAPI

from reels.config import Settings
from reels.container import Container
from reels.enums.app_env import AppEnv
from reels.main import create_app
from tests.support.database import prepare_test_database, truncate_all
from tests.support.fixed_clock import FixedClock


@pytest.fixture(scope="session")
def settings() -> Settings:
    cfg = Settings(app_env=AppEnv.TESTING, argon2_time_cost=1, argon2_memory_kib=8, argon2_parallelism=1)
    cfg.database_url = cfg.test_database_url
    return cfg


@pytest.fixture(scope="session", autouse=True)
def _migrated_database(settings: Settings) -> None:
    prepare_test_database(settings.test_database_url)


@pytest.fixture(autouse=True)
async def _empty_database(settings: Settings) -> None:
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
