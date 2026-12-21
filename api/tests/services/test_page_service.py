import copy
from datetime import time

from reels.auth.actor import Actor
from reels.container import Container
from reels.dtos.page import PageWriteDto, SlotWriteDto
from reels.integrations.instagram.fake import FakeInstagram
from reels.integrations.storage.fake import FakeStorage
from reels.integrations.telegram.fake import FakeTelegram
from reels.result import Err, Ok
from tests.support.reels import PROFILE


def dto(**over: object) -> PageWriteDto:
    base: dict[str, object] = {
        "name": "[Claude QA] Page",
        "slug": "qa-page",
        "profile": copy.deepcopy(PROFILE),
    }
    return PageWriteDto.model_validate({**base, **over})


async def test_create_page_hides_the_token(container: Container, owner: Actor) -> None:
    result = await container.page_service().create(owner, dto(igUserId="ig-1", igAccessToken="secret-token"))
    assert isinstance(result, Ok)
    assert result.value.ig_connected is True and "secret-token" not in result.value.model_dump_json()
    async with container.unit_of_work() as uow:
        stored = await uow.pages.get(result.value.id)
    assert stored is not None and stored.ig_access_token_cipher not in (None, "secret-token")


async def test_create_validates_pickers_slug_and_timezone(container: Container, owner: Actor) -> None:
    svc = container.page_service()
    bad_voice = copy.deepcopy(PROFILE)
    bad_voice["voice"]["name"] = "Nobody"
    assert await svc.create(owner, dto(profile=bad_voice)) == Err("pages.profile.unknown_voice")
    bad_font = copy.deepcopy(PROFILE)
    bad_font["brand"]["font"] = "Comic Sans"
    assert await svc.create(owner, dto(profile=bad_font)) == Err("pages.profile.unknown_font")
    assert await svc.create(owner, dto(timezone="Mars/Base")) == Err("pages.invalid_timezone")
    assert isinstance(await svc.create(owner, dto()), Ok)
    assert await svc.create(owner, dto()) == Err("pages.slug_exists")


async def test_writes_need_permission(container: Container, owner: Actor) -> None:
    assert await container.page_service().create(Actor.system(), dto()) == Err("auth.forbidden")


async def test_update_keeps_assets_and_token_when_blank(
    container: Container, owner: Actor, storage: FakeStorage
) -> None:
    svc = container.page_service()
    created = await svc.create(owner, dto(igUserId="ig-1", igAccessToken="tok"))
    assert isinstance(created, Ok)
    page_id = created.value.id
    assert isinstance(await svc.add_asset(owner, page_id, "logo.png", "image/png", b"png"), Ok)
    updated = await svc.update(owner, page_id, dto(name="Renamed", igUserId="ig-1"))
    assert (
        isinstance(updated, Ok)
        and updated.value.ig_connected
        and updated.value.profile["assets"] == ["logo.png"]
    )


async def test_assets_validated_and_stored(container: Container, owner: Actor, storage: FakeStorage) -> None:
    svc = container.page_service()
    page = await svc.create(owner, dto())
    assert isinstance(page, Ok)
    pid = page.value.id
    assert await svc.add_asset(owner, pid, "../x.png", "image/png", b"x") == Err("pages.asset_invalid_name")
    assert await svc.add_asset(owner, pid, "a.gif", "image/gif", b"x") == Err("pages.asset_invalid_type")
    assert await svc.add_asset(owner, pid, "a.png", "image/png", b"") == Err("pages.asset_invalid_size")
    assert isinstance(await svc.add_asset(owner, pid, "a.png", "image/png", b"x"), Ok)
    assert f"pages/{pid}/assets/a.png" in storage.objects
    listed = await svc.list_assets(pid)
    assert isinstance(listed, Ok) and [a.name for a in listed.value] == ["a.png"]
    assert isinstance(await svc.delete_asset(owner, pid, "a.png"), Ok)
    assert storage.objects == {}
    assert await svc.delete_asset(owner, pid, "a.png") == Err("pages.asset_not_found")


async def test_slots_crud_and_uniqueness(container: Container, owner: Actor) -> None:
    svc = container.page_service()
    page = await svc.create(owner, dto())
    assert isinstance(page, Ok)
    pid = page.value.id
    made = await svc.add_slot(owner, pid, SlotWriteDto(weekday=1, local_time=time(10, 0)))
    assert isinstance(made, Ok)
    assert await svc.add_slot(owner, pid, SlotWriteDto(weekday=1, local_time=time(10, 0))) == Err(
        "slots.exists"
    )
    changed = await svc.update_slot(
        owner, pid, made.value.id, SlotWriteDto(weekday=2, local_time=time(11, 0), active=False)
    )
    assert isinstance(changed, Ok) and changed.value.active is False
    assert isinstance(await svc.delete_slot(owner, pid, made.value.id), Ok)
    again = await svc.add_slot(
        owner, pid, SlotWriteDto(weekday=2, local_time=time(11, 0))
    )  # revives the deleted row
    assert isinstance(again, Ok)


async def test_delete_refused_while_reels_are_in_flight(container: Container, owner: Actor) -> None:
    from datetime import UTC, datetime

    from reels.enums.reel_status import ReelStatus
    from tests.support.reels import make_page, make_reel

    page = await make_page(container)
    await make_reel(container, page.id, ReelStatus.PLANNED, datetime(2030, 1, 1, tzinfo=UTC))
    assert await container.page_service().delete(owner, page.id) == Err("pages.in_use")
    empty = await make_page(container, "empty")
    assert isinstance(await container.page_service().delete(owner, empty.id), Ok)


async def test_connection_tests(
    container: Container, owner: Actor, instagram: FakeInstagram, telegram: FakeTelegram
) -> None:
    from tests.support.reels import make_page

    page = await make_page(container)
    ig = await container.page_service().test_instagram(owner, page.id)
    assert isinstance(ig, Ok) and ig.value.ok and ig.value.detail == "fake_ig-1"
    tg = await container.page_service().test_telegram(owner, page.id)
    assert isinstance(tg, Ok) and tg.value.ok and len(telegram.calls) == 1
    bare = await make_page(container, "bare", telegram_chat_id=None, instagram=False)
    ig2 = await container.page_service().test_instagram(owner, bare.id)
    assert isinstance(ig2, Ok) and not ig2.value.ok
