from reels.config import Settings
from reels.constants import scenarios as qa
from reels.container import Container
from reels.enums.app_env import AppEnv
from reels.enums.plan_item_source import PlanItemSource
from reels.enums.reel_status import ReelStatus
from reels.enums.role_key import RoleKey
from reels.result import Err, Ok
from tests.support.fixed_clock import FixedClock


async def test_seed_creates_the_qa_page_with_slots_plan_items_and_every_reel_status(
    container: Container,
) -> None:
    result = await container.scenario_service().seed()
    assert isinstance(result, Ok) and result.value.created
    assert result.value.slots == 3 and result.value.plan_items == 5
    async with container.unit_of_work() as uow:
        page = await uow.pages.get_by_slug(qa.QA_PAGE_SLUG)
        assert page is not None and page.name.startswith("[Claude QA]")
        reels = await uow.reels.for_page(page.id)
        items = await uow.plan_items.for_page(page.id)
    assert {r.status for r in reels} == set(ReelStatus)
    assert all(r.title.startswith("[Claude QA]") for r in reels)
    assert {PlanItemSource.OWNER, PlanItemSource.AGENT} <= {i.source for i in items}
    assert any(i.used for i in items) and any(not i.used for i in items)
    approved = [r for r in reels if r.status in {ReelStatus.APPROVED, ReelStatus.PUBLISHED}]
    assert all(r.approved_version == r.current_version for r in approved)
    assert next(r for r in reels if r.status is ReelStatus.FAILED).last_error


async def test_seed_creates_a_working_reviewer_demo_account_and_is_idempotent(container: Container) -> None:
    first = await container.scenario_service().seed()
    second = await container.scenario_service().seed()
    assert isinstance(first, Ok) and isinstance(second, Ok) and not second.value.created
    assert second.value.reels == first.value.reels
    login = await container.auth_service().login(qa.QA_REVIEWER_EMAIL, qa.QA_REVIEWER_PASSWORD, None, None)
    assert isinstance(login, Ok)
    assert "reels:approve" in login.value.me.permissions and "users:manage" not in login.value.me.permissions
    assert [r.system_key for r in login.value.me.user.roles] == [RoleKey.REVIEWER]


async def test_seed_refuses_on_a_server(settings: Settings, clock: FixedClock) -> None:
    from reels.container import Container as C

    prod = settings.model_copy(update={"app_env": AppEnv.PRODUCTION})
    container = C(prod, clock)
    try:
        assert await container.scenario_service().seed() == Err("seed.refused_on_server")
    finally:
        await container.close()
