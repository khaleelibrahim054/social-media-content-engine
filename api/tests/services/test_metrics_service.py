from datetime import timedelta

from reels.constants.audit_actions import AuditAction
from reels.container import Container
from reels.enums.reel_status import ReelStatus as S
from reels.integrations.errors import InstagramTokenError
from reels.integrations.instagram.fake import FakeInstagram
from reels.repositories.page_repository import PageRecord
from reels.result import Err, Ok
from tests.support.fixed_clock import FixedClock
from tests.support.reels import make_page, make_reel


async def published(
    container: Container, page: PageRecord, clock: FixedClock, days_ago: int, media: str | None
):  # type: ignore[no-untyped-def]
    reel = await make_reel(
        container, page.id, S.PUBLISHED, clock.now() - timedelta(days=days_ago), 1, 1, True
    )
    async with container.unit_of_work() as uow:
        await uow.reels.update(
            reel,
            ig_media_id=media,
            published_at=clock.now() - timedelta(days=days_ago),
            permalink="https://ig/x",
        )
        await uow.commit()
    return reel


async def snapshot(container: Container, reel, at, views: int, reach: int, likes: int = 0, skip=None) -> None:  # type: ignore[no-untyped-def]
    async with container.unit_of_work() as uow:
        await uow.metrics.add_snapshot(reel, at, views, reach, likes, 1, 2, 3, skip, {})
        await uow.commit()


async def test_collect_metrics_stores_a_snapshot_per_run_with_no_derived_values(
    container: Container, clock: FixedClock, page: PageRecord, instagram: FakeInstagram
) -> None:
    reel = await published(container, page, clock, 1, "media-9")
    service = container.instagram_maintenance_service()
    assert isinstance(await service.collect_metrics(reel), Ok)
    clock.advance(hours=6)
    assert isinstance(await service.collect_metrics(reel), Ok)
    async with container.unit_of_work() as uow:
        assert await uow.metrics.count(reel) == 2
        assert await uow.metrics.last_taken_at(reel) == clock.now()
    from reels.db.models.metric_snapshot import MetricSnapshot

    assert not [c for c in MetricSnapshot.__table__.columns.keys() if "engagement" in c]  # noqa: SIM118


async def test_collect_metrics_without_a_connection_or_media_is_an_error(
    container: Container, clock: FixedClock
) -> None:
    bare = await make_page(container, "qa-bare", instagram=False)
    reel = await published(container, bare, clock, 1, "m")
    assert await container.instagram_maintenance_service().collect_metrics(reel) == Err(
        "metrics.not_connected"
    )
    unposted = await published(container, bare, clock, 1, None)
    assert await container.instagram_maintenance_service().collect_metrics(unposted) == Err("reels.not_found")


async def test_expired_token_ends_metrics_collection_with_a_message(
    container: Container, clock: FixedClock, page: PageRecord, instagram: FakeInstagram
) -> None:
    reel = await published(container, page, clock, 1, "m")

    async def expired(*_: object) -> None:
        raise InstagramTokenError("190")

    instagram.media_insights = expired  # type: ignore[method-assign]
    assert await container.instagram_maintenance_service().collect_metrics(reel) == Err(
        "metrics.token_expired"
    )
    instagram.refresh_token = expired  # type: ignore[method-assign]
    assert await container.instagram_maintenance_service().refresh_token(page.id) == Err(
        "metrics.token_expired"
    )


async def test_refresh_token_stores_the_new_token_and_expiry(
    container: Container, clock: FixedClock, page: PageRecord, instagram: FakeInstagram
) -> None:
    assert isinstance(await container.instagram_maintenance_service().refresh_token(page.id), Ok)
    async with container.unit_of_work() as uow:
        fresh = await uow.pages.get(page.id)
    assert fresh is not None and fresh.ig_token_expires_at == clock.now() + timedelta(seconds=5_184_000)
    assert fresh.ig_access_token_cipher != page.ig_access_token_cipher
    assert "refreshed-token-1" not in (fresh.ig_access_token_cipher or "")  # stored encrypted
    from reels.domain.token_cipher import TokenCipher

    cipher = TokenCipher(container.settings.app_encryption_key)
    assert cipher.decrypt(fresh.ig_access_token_cipher or "") == "refreshed-token-1"
    from tests.support.reels import audit_count

    assert await audit_count(container, AuditAction.IG_TOKEN_REFRESHED) == 1


async def test_overview_derives_engagement_skip_rate_and_rankings_from_latest_snapshots(
    container: Container, clock: FixedClock, page: PageRecord
) -> None:
    a = await published(container, page, clock, 2, "a")
    b = await published(container, page, clock, 3, "b")
    c = await published(container, page, clock, 4, "c")  # no snapshot yet: not counted
    await snapshot(container, a, clock.now() - timedelta(days=1), 10, 10)  # superseded by the next one
    await snapshot(container, a, clock.now(), 1000, 800, likes=80, skip=0.2)  # interactions 80+1+2+3 = 86
    await snapshot(container, b, clock.now(), 200, 200, likes=10, skip=0.6)  # 16
    result = await container.metrics_service().overview(page.id, None, None)
    assert isinstance(result, Ok)
    o = result.value
    assert (o.reels, o.views, o.reach, o.likes) == (2, 1200, 1000, 90)
    assert o.engagement_rate == 0.102  # (86 + 16) / 1000
    assert o.skip_rate == 0.2667  # (0.2*1000 + 0.6*200) / 1200
    assert [r.reel_id for r in o.top] == [a, b] and [r.reel_id for r in o.bottom] == []
    assert o.top[0].engagement_rate == 0.1075 and c not in [r.reel_id for r in o.top]
    assert o.best_time is not None


async def test_overview_respects_page_filter_window_and_validates_input(
    container: Container, clock: FixedClock, page: PageRecord
) -> None:
    other = await make_page(container, "qa-other")
    mine = await published(container, page, clock, 2, "a")
    theirs = await published(container, other, clock, 2, "b")
    old = await published(container, page, clock, 90, "old")
    for r in (mine, theirs, old):
        await snapshot(container, r, clock.now(), 100, 100)
    service = container.metrics_service()
    only = await service.overview(page.id, None, None)  # default window: METRICS_WINDOW_DAYS (30)
    assert isinstance(only, Ok) and only.value.reels == 1
    both = await service.overview(None, None, None)
    assert isinstance(both, Ok) and both.value.reels == 2
    wide = await service.overview(None, clock.now() - timedelta(days=120), clock.now())
    assert isinstance(wide, Ok) and wide.value.reels == 3
    assert await service.overview(None, clock.now(), clock.now() - timedelta(days=1)) == Err(
        "metrics.invalid_range"
    )
    assert await service.overview(None, clock.now().replace(tzinfo=None), clock.now()) == Err(
        "metrics.invalid_range"
    )
    import uuid

    assert await service.overview(uuid.uuid4(), None, None) == Err("pages.not_found")


async def test_reels_list_has_latest_series_and_pagination(
    container: Container, clock: FixedClock, page: PageRecord
) -> None:
    a = await published(container, page, clock, 1, "a")
    b = await published(container, page, clock, 2, "b")
    for hours in (12, 6, 0):
        await snapshot(container, a, clock.now() - timedelta(hours=hours), 100 + hours, 50, likes=5)
    first = await container.metrics_service().reels(page.id, None, None, 1, 0)
    assert isinstance(first, Ok) and first.value.total == 2 and [i.reel_id for i in first.value.items] == [a]
    item = first.value.items[0]
    assert item.latest is not None and item.latest.views == 100
    assert [p.views for p in item.series] == [112, 106, 100]  # oldest first
    assert item.engagement_rate == 0.22  # (5+1+2+3)/50
    second = await container.metrics_service().reels(page.id, None, None, 1, 1)
    assert isinstance(second, Ok) and second.value.items[0].reel_id == b
    assert second.value.items[0].latest is None and second.value.items[0].engagement_rate is None
