import pytest

from reels.auth.actor import Actor
from reels.container import Container
from reels.dtos.job import JobDto, JobFilter
from reels.enums.job_type import JobType
from reels.integrations.instagram.fake import FakeInstagram
from reels.integrations.storage.fake import FakeStorage
from reels.integrations.telegram.fake import FakeTelegram
from reels.repositories.page_repository import PageRecord
from tests.support.factories import OWNER_EMAIL, full_actor, make_user
from tests.support.reels import make_page


async def _no_sleep(_: float) -> None:
    return None


@pytest.fixture
async def owner(container: Container) -> Actor:
    return full_actor(await make_user(container, OWNER_EMAIL))


@pytest.fixture
async def page(container: Container) -> PageRecord:
    return await make_page(container)


@pytest.fixture(autouse=True)
def _instant_polling(container: Container) -> None:
    container.sleep = _no_sleep


@pytest.fixture
def telegram(container: Container) -> FakeTelegram:
    assert isinstance(container.telegram, FakeTelegram)
    return container.telegram


@pytest.fixture
def instagram(container: Container) -> FakeInstagram:
    assert isinstance(container.instagram, FakeInstagram)
    return container.instagram


@pytest.fixture
def storage(container: Container) -> FakeStorage:
    assert isinstance(container.storage, FakeStorage)
    return container.storage


async def jobs_of(container: Container, job_type: JobType | None = None) -> list[JobDto]:
    return (await container.job_service().list_jobs(JobFilter(type=job_type))).items
