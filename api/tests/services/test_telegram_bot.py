from datetime import timedelta

import pytest

from reels.constants.audit_actions import AuditAction
from reels.constants.permissions import Permission
from reels.container import Container
from reels.dtos.audit import AuditFilter
from reels.enums.approval_action import ApprovalAction
from reels.enums.feedback_source import FeedbackSource
from reels.enums.job_type import JobType
from reels.enums.reel_status import ReelStatus as S
from reels.enums.role_key import RoleKey
from reels.integrations.storage.fake import FakeStorage
from reels.integrations.telegram.fake import FakeTelegram
from reels.messages import message_for
from reels.repositories.page_repository import PageRecord
from reels.services.telegram_bot_service import BotCommand, parse_command
from tests.services.conftest import jobs_of
from tests.support.factories import OWNER_EMAIL, make_user
from tests.support.fixed_clock import FixedClock
from tests.support.reels import audit_count, make_reel
from tests.support.telegram import (
    CHAT,
    TG_USER,
    answers,
    callback,
    link_telegram,
    sent_texts,
    tap,
    text,
)

KEY = "reels/v1.mp4"


@pytest.fixture(autouse=True)
def _allowed_chat(container: Container, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(container.settings, "telegram_allowed_chat_ids", str(CHAT))


@pytest.fixture
async def linked_owner(container: Container):  # type: ignore[no-untyped-def]
    user = await make_user(container, OWNER_EMAIL)
    await link_telegram(container, user.id)
    return user


async def awaiting(container: Container, clock: FixedClock, page: PageRecord, storage: FakeStorage):  # type: ignore[no-untyped-def]
    """A reel awaiting approval whose approval message was sent (so its buttons exist)."""
    await storage.put(KEY, b"video", "video/mp4")
    reel_id = await make_reel(
        container, page.id, S.AWAITING_APPROVAL, clock.now() + timedelta(days=2), 1, video_key=KEY
    )
    assert (await container.notification_service().notify_approval(reel_id, 1)).__class__.__name__ == "Ok"
    return reel_id


async def reel_of(container: Container, reel_id):  # type: ignore[no-untyped-def]
    async with container.unit_of_work() as uow:
        reel = await uow.reels.get(reel_id)
    assert reel is not None
    return reel


async def test_approve_button_approves_and_clears_buttons(
    container: Container,
    clock: FixedClock,
    page: PageRecord,
    storage: FakeStorage,
    telegram: FakeTelegram,
    linked_owner,
) -> None:
    reel_id = await awaiting(container, clock, page, storage)
    await container.telegram_bot_service().handle_callback(tap(telegram, "telegram.btn_approve"))
    reel = await reel_of(container, reel_id)
    assert reel.status is S.APPROVED and reel.approved_version == 1 and reel.approved_by == linked_owner.id
    assert await audit_count(container, AuditAction.REEL_APPROVED) == 1
    assert any(c.method == "edit_buttons" and c.buttons is None for c in telegram.calls)
    assert "approved" in sent_texts(telegram)[-1]
    assert answers(telegram) == [None]


async def test_stale_button_is_refused(
    container: Container,
    clock: FixedClock,
    page: PageRecord,
    storage: FakeStorage,
    telegram: FakeTelegram,
    linked_owner,
) -> None:
    reel_id = await awaiting(container, clock, page, storage)
    approve = tap(telegram, "telegram.btn_approve")
    async with container.unit_of_work() as uow:  # a new version arrived after the message was sent
        await uow.reels.add_version(reel_id, 2, {"scenes": []}, "c2", [])
        await uow.reels.update(reel_id, current_version=2)
        await uow.commit()
    await container.telegram_bot_service().handle_callback(approve)
    reel = await reel_of(container, reel_id)
    assert reel.status is S.AWAITING_APPROVAL and reel.approved_version is None
    assert answers(telegram) == [message_for("reels.approve.stale_version")]
    assert await audit_count(container, AuditAction.REEL_REFUSED) == 1
    assert await audit_count(container, AuditAction.REEL_APPROVED) == 0


async def test_changes_reply_becomes_feedback_and_queues_regeneration(
    container: Container,
    clock: FixedClock,
    page: PageRecord,
    storage: FakeStorage,
    telegram: FakeTelegram,
    linked_owner,
) -> None:
    reel_id = await awaiting(container, clock, page, storage)
    bot = container.telegram_bot_service()
    await bot.handle_callback(tap(telegram, "telegram.btn_changes"))
    prompt = telegram.calls[-1 - 1] if telegram.calls[-1].method == "answer_callback" else telegram.calls[-1]
    assert prompt.method == "send_message" and prompt.force_reply
    assert "v1" in (prompt.text or "")
    await bot.handle_text(text("Make the hook shorter", reply_to=prompt.message_id))
    reel = await reel_of(container, reel_id)
    assert reel.status is S.REGENERATING and reel.approved_version is None
    async with container.unit_of_work() as uow:
        feedback = await uow.reels.feedback(reel_id)
    assert [(f.comment, f.source, f.version) for f in feedback] == [
        ("Make the hook shorter", FeedbackSource.TELEGRAM, 1)
    ]
    assert len(await jobs_of(container, JobType.REGENERATE_REEL)) == 1
    assert any(
        c.method == "edit_buttons" and c.message_id == 1000 for c in telegram.calls
    )  # old buttons gone


async def test_comment_command_replying_to_the_video(
    container: Container,
    clock: FixedClock,
    page: PageRecord,
    storage: FakeStorage,
    telegram: FakeTelegram,
    linked_owner,
) -> None:
    reel_id = await awaiting(container, clock, page, storage)
    bot = container.telegram_bot_service()
    await bot.handle_text(text("/comment Louder music"))
    assert sent_texts(telegram)[-1] == message_for("telegram.comment_needs_reply")
    await bot.handle_text(text("/comment Louder music", reply_to=1000))
    assert (await reel_of(container, reel_id)).status is S.REGENERATING
    async with container.unit_of_work() as uow:
        assert [f.comment for f in await uow.reels.feedback(reel_id)] == ["Louder music"]


async def test_plain_text_that_is_not_an_answer_is_not_feedback(
    container: Container,
    clock: FixedClock,
    page: PageRecord,
    storage: FakeStorage,
    telegram: FakeTelegram,
    linked_owner,
) -> None:
    reel_id = await awaiting(container, clock, page, storage)
    bot = container.telegram_bot_service()
    await bot.handle_text(text("looks nice"))
    await bot.handle_text(text("looks nice", reply_to=1000))  # reply to the video, not to a prompt
    assert (await reel_of(container, reel_id)).status is S.AWAITING_APPROVAL
    assert sent_texts(telegram)[-2:] == [message_for("telegram.reply_unknown")] * 2


async def test_second_reply_to_the_same_prompt_does_not_regenerate_twice(
    container: Container,
    clock: FixedClock,
    page: PageRecord,
    storage: FakeStorage,
    telegram: FakeTelegram,
    linked_owner,
) -> None:
    reel_id = await awaiting(container, clock, page, storage)
    bot = container.telegram_bot_service()
    await bot.handle_callback(tap(telegram, "telegram.btn_changes"))
    prompt = next(c for c in telegram.calls if c.force_reply)
    await bot.handle_text(text("one", reply_to=prompt.message_id))
    await bot.handle_text(text("two", reply_to=prompt.message_id))
    assert len(await jobs_of(container, JobType.REGENERATE_REEL)) == 1
    async with container.unit_of_work() as uow:
        assert len(await uow.reels.feedback(reel_id)) == 1


async def test_unknown_chat_is_ignored_and_audited(
    container: Container,
    clock: FixedClock,
    page: PageRecord,
    storage: FakeStorage,
    telegram: FakeTelegram,
    linked_owner,
) -> None:
    reel_id = await awaiting(container, clock, page, storage)
    calls_before = len(telegram.calls)
    bot = container.telegram_bot_service()
    approve = tap(telegram, "telegram.btn_approve")
    await bot.handle_callback(approve.model_copy(update={"chat_id": 999}))
    await bot.handle_text(text("/status", chat_id=999))
    assert len(telegram.calls) == calls_before  # not even an answer
    assert (await reel_of(container, reel_id)).status is S.AWAITING_APPROVAL
    assert await audit_count(container, AuditAction.TELEGRAM_IGNORED) == 2
    page_audit = await container.audit_service().search(
        AuditFilter(action=AuditAction.TELEGRAM_IGNORED.value)
    )
    assert page_audit.items[0].data["chat_id"] == 999


async def test_unlinked_sender_cannot_act(
    container: Container, clock: FixedClock, page: PageRecord, storage: FakeStorage, telegram: FakeTelegram
) -> None:
    reel_id = await awaiting(container, clock, page, storage)
    await make_user(container, OWNER_EMAIL)  # exists but never linked
    bot = container.telegram_bot_service()
    await bot.handle_callback(tap(telegram, "telegram.btn_approve"))
    await bot.handle_text(text("/queue"))
    assert (await reel_of(container, reel_id)).status is S.AWAITING_APPROVAL
    assert answers(telegram) == [message_for("telegram.not_linked")]
    assert sent_texts(telegram)[-1] == message_for("telegram.not_linked")
    assert await audit_count(container, AuditAction.TELEGRAM_REFUSED) == 2


async def test_linked_user_without_the_permission_is_refused(
    container: Container, clock: FixedClock, page: PageRecord, storage: FakeStorage, telegram: FakeTelegram
) -> None:
    reel_id = await awaiting(container, clock, page, storage)
    viewer = await make_user(container, "viewer@example.test", role=None)
    await link_telegram(container, viewer.id)
    await container.telegram_bot_service().handle_callback(tap(telegram, "telegram.btn_approve"))
    assert (await reel_of(container, reel_id)).status is S.AWAITING_APPROVAL
    assert answers(telegram) == [message_for("auth.forbidden")]


async def test_reviewer_role_can_approve_but_not_drop(
    container: Container, clock: FixedClock, page: PageRecord, storage: FakeStorage, telegram: FakeTelegram
) -> None:
    reel_id = await awaiting(container, clock, page, storage)
    reviewer = await make_user(container, "rev@example.test", role=RoleKey.REVIEWER)
    await link_telegram(container, reviewer.id)
    bot = container.telegram_bot_service()
    await bot.handle_callback(tap(telegram, "telegram.btn_drop"))
    assert (await reel_of(container, reel_id)).status is S.AWAITING_APPROVAL
    await bot.handle_callback(tap(telegram, "telegram.btn_approve"))
    assert (await reel_of(container, reel_id)).status is S.APPROVED
    assert Permission.REELS_DROP.value not in {p.value for p in (await _permissions(container, reviewer.id))}


async def _permissions(container: Container, user_id):  # type: ignore[no-untyped-def]
    actor = await container.telegram_link_service().actor_for(TG_USER)
    assert actor is not None and actor.user_id == user_id
    return actor.permissions


async def test_next_free_slot_reschedules(
    container: Container,
    clock: FixedClock,
    page: PageRecord,
    storage: FakeStorage,
    telegram: FakeTelegram,
    linked_owner,
) -> None:
    reel_id = await awaiting(container, clock, page, storage)
    before = (await reel_of(container, reel_id)).scheduled_at
    bot = container.telegram_bot_service()
    await bot.handle_callback(tap(telegram, "telegram.btn_reschedule"))
    menu = telegram.calls[-2] if telegram.calls[-1].method == "answer_callback" else telegram.calls[-1]
    assert [b.label for b in menu.buttons[0]] == [  # type: ignore[index]
        message_for("telegram.btn_next_slot"),
        message_for("telegram.btn_plus_one_day"),
    ]
    assert menu.buttons[1][0].url is not None  # type: ignore[index]
    await bot.handle_callback(tap(telegram, "telegram.btn_next_slot", message_id=menu.message_id or 0))
    after = (await reel_of(container, reel_id)).scheduled_at
    assert after != before and after > clock.now()
    assert await audit_count(container, AuditAction.REEL_RESCHEDULED) == 1
    assert any(c.method == "edit_buttons" and c.message_id == menu.message_id for c in telegram.calls)


async def test_plus_one_day_moves_the_reel_by_a_day(
    container: Container,
    clock: FixedClock,
    page: PageRecord,
    storage: FakeStorage,
    telegram: FakeTelegram,
    linked_owner,
) -> None:
    reel_id = await awaiting(container, clock, page, storage)
    before = (await reel_of(container, reel_id)).scheduled_at
    bot = container.telegram_bot_service()
    await bot.handle_callback(tap(telegram, "telegram.btn_reschedule"))
    await bot.handle_callback(tap(telegram, "telegram.btn_plus_one_day"))
    assert (await reel_of(container, reel_id)).scheduled_at == before + timedelta(days=1)


async def test_drop_button_drops_the_reel(
    container: Container,
    clock: FixedClock,
    page: PageRecord,
    storage: FakeStorage,
    telegram: FakeTelegram,
    linked_owner,
) -> None:
    reel_id = await awaiting(container, clock, page, storage)
    await container.telegram_bot_service().handle_callback(tap(telegram, "telegram.btn_drop"))
    assert (await reel_of(container, reel_id)).status is S.DROPPED
    assert await audit_count(container, AuditAction.REEL_DROPPED) == 1
    assert any(c.method == "edit_buttons" for c in telegram.calls)


async def test_tokens_are_single_use(
    container: Container,
    clock: FixedClock,
    page: PageRecord,
    storage: FakeStorage,
    telegram: FakeTelegram,
    linked_owner,
) -> None:
    await awaiting(container, clock, page, storage)
    bot = container.telegram_bot_service()
    approve = tap(telegram, "telegram.btn_approve")
    await bot.handle_callback(approve)
    await bot.handle_callback(approve)
    assert answers(telegram)[-1] == message_for("telegram.button_used")
    assert await audit_count(container, AuditAction.REEL_APPROVED) == 1


async def test_tokens_expire(
    container: Container,
    clock: FixedClock,
    page: PageRecord,
    storage: FakeStorage,
    telegram: FakeTelegram,
    linked_owner,
) -> None:
    reel_id = await awaiting(container, clock, page, storage)
    approve = tap(telegram, "telegram.btn_approve")
    clock.advance(hours=container.settings.approval_token_ttl_hours, seconds=1)
    await container.telegram_bot_service().handle_callback(approve)
    assert answers(telegram) == [message_for("telegram.button_expired")]
    assert (await reel_of(container, reel_id)).status is S.AWAITING_APPROVAL


async def test_unknown_token_is_refused(container: Container, telegram: FakeTelegram, linked_owner) -> None:
    await container.telegram_bot_service().handle_callback(callback("a:nonsense"))
    assert answers(telegram) == [message_for("telegram.button_unknown")]
    assert await audit_count(container, AuditAction.REEL_REFUSED) == 1


async def test_callback_without_our_prefix_is_ignored(container: Container, telegram: FakeTelegram) -> None:
    await container.telegram_bot_service().handle_callback(callback("other:1"))
    assert telegram.calls == []


async def test_a_new_version_removes_the_old_buttons(
    container: Container, clock: FixedClock, page: PageRecord, storage: FakeStorage, telegram: FakeTelegram
) -> None:
    reel_id = await awaiting(container, clock, page, storage)
    first = next(c for c in telegram.calls if c.method == "send_video")
    async with container.unit_of_work() as uow:
        await uow.reels.add_version(reel_id, 2, {"scenes": []}, "c2", [])
        await uow.reels.update(reel_id, current_version=2)
        await uow.commit()
    await container.notification_service().notify_approval(reel_id, 2)
    cleared = [c for c in telegram.calls if c.method == "edit_buttons"]
    assert [(c.message_id, c.buttons) for c in cleared] == [(first.message_id, None)]
    # the cleanup happens once: a third notification does not touch the first message again
    await container.notification_service().notify_approval(reel_id, 2)
    assert len([c for c in telegram.calls if c.method == "edit_buttons"]) == 1


async def test_status_and_queue_lists(
    container: Container,
    clock: FixedClock,
    page: PageRecord,
    storage: FakeStorage,
    telegram: FakeTelegram,
    linked_owner,
) -> None:
    await awaiting(container, clock, page, storage)
    await make_reel(container, page.id, S.PUBLISHED, clock.now() - timedelta(days=1), 1)
    bot = container.telegram_bot_service()
    await bot.handle_text(text("/status@SomeBot"))
    status = sent_texts(telegram)[-1]
    assert (
        page.name in status
        and "[Claude QA] reel" in status
        and message_for("enum.reel_status.awaiting_approval") in status
    )
    assert status.count("•") == 1  # the published reel is not upcoming
    await bot.handle_text(text("/queue"))
    queue = telegram.calls[-1]
    assert message_for("telegram.queue_title") in (queue.text or "")
    assert queue.buttons and queue.buttons[0][0].url


async def test_empty_lists_and_help(container: Container, telegram: FakeTelegram, linked_owner) -> None:
    bot = container.telegram_bot_service()
    await bot.handle_text(text("/status"))
    await bot.handle_text(text("/queue"))
    await bot.handle_text(text("/help"))
    await bot.handle_text(text("/whatever"))
    assert sent_texts(telegram) == [
        message_for("telegram.nothing_upcoming"),
        message_for("telegram.nothing_queued"),
        message_for("telegram.help"),
        message_for("telegram.unknown_command"),
    ]


async def test_link_flow(container: Container, telegram: FakeTelegram, clock: FixedClock) -> None:
    user = await make_user(container, OWNER_EMAIL)
    from tests.support.factories import full_actor

    issued = await container.telegram_link_service().issue_code(full_actor(user))
    code = issued.value.code  # type: ignore[union-attr]
    bot = container.telegram_bot_service()
    await bot.handle_text(text("/link"))
    await bot.handle_text(text("/link wrong"))
    await bot.handle_text(text(f"/link {code}"))
    await bot.handle_text(text(f"/link {code}"))  # single use
    assert sent_texts(telegram) == [
        message_for("telegram.link.missing_code"),
        message_for("telegram.link.invalid"),
        message_for("telegram.linked").format(name=user.name),
        message_for("telegram.link.invalid"),
    ]
    async with container.unit_of_work() as uow:
        assert (await uow.users.get(user.id)).telegram_user_id == TG_USER  # type: ignore[union-attr]
    assert await audit_count(container, AuditAction.TELEGRAM_LINKED) == 1
    assert await audit_count(container, AuditAction.TELEGRAM_LINK_FAILED) == 2
    assert await audit_count(container, AuditAction.TELEGRAM_LINK_CODE_ISSUED) == 1


async def test_link_code_expires_and_is_replaced_by_a_newer_one(
    container: Container, telegram: FakeTelegram, clock: FixedClock
) -> None:
    from tests.support.factories import full_actor

    actor = full_actor(await make_user(container, OWNER_EMAIL))
    links = container.telegram_link_service()
    old = (await links.issue_code(actor)).value.code  # type: ignore[union-attr]
    new = (await links.issue_code(actor)).value.code  # type: ignore[union-attr]
    bot = container.telegram_bot_service()
    await bot.handle_text(text(f"/link {old}"))
    clock.advance(minutes=container.settings.telegram_link_code_ttl_minutes, seconds=1)
    await bot.handle_text(text(f"/link {new}"))
    assert sent_texts(telegram) == [message_for("telegram.link.invalid")] * 2
    assert await links.actor_for(TG_USER) is None


async def test_telegram_account_cannot_be_linked_to_two_users(
    container: Container, telegram: FakeTelegram, linked_owner
) -> None:
    from tests.support.factories import full_actor

    other = await make_user(container, "other@example.test")
    code = (await container.telegram_link_service().issue_code(full_actor(other))).value.code  # type: ignore[union-attr]
    await container.telegram_bot_service().handle_text(text(f"/link {code}"))
    assert sent_texts(telegram) == [message_for("telegram.link.already_linked")]


async def test_disabled_user_is_not_an_actor(container: Container, linked_owner) -> None:
    from reels.enums.user_status import UserStatus

    async with container.unit_of_work() as uow:
        await uow.users.set_status(linked_owner.id, UserStatus.DISABLED)
        await uow.commit()
    assert await container.telegram_link_service().actor_for(TG_USER) is None


def test_parse_command() -> None:
    assert parse_command("/status") == (BotCommand.STATUS, "", True)
    assert parse_command("/Comment@MyBot  make it shorter ") == (BotCommand.COMMENT, "make it shorter", True)
    assert parse_command("/nope now") == (None, "", True)
    assert parse_command("  hello ") == (None, "hello", False)
    assert ApprovalAction.PLUS_ONE_DAY.value == "plus_one_day"


async def test_refused_tap_keeps_the_button_alive_and_is_audited(
    container: Container, clock: FixedClock, page: PageRecord, storage: FakeStorage, telegram: FakeTelegram
) -> None:
    reel_id = await awaiting(container, clock, page, storage)
    viewer = await make_user(container, "viewer@example.test", role=None)
    await link_telegram(container, viewer.id, telegram_user_id=888)
    owner = await make_user(container, OWNER_EMAIL)
    await link_telegram(container, owner.id)
    bot = container.telegram_bot_service()
    approve = tap(telegram, "telegram.btn_approve")
    await bot.handle_callback(approve.model_copy(update={"user_id": 888}))
    assert answers(telegram) == [message_for("auth.forbidden")]
    assert await audit_count(container, AuditAction.REEL_REFUSED) == 1
    await bot.handle_callback(approve)  # the real approver taps the very same button afterwards
    assert (await reel_of(container, reel_id)).status is S.APPROVED


async def test_other_buttons_of_the_message_die_with_the_decision(
    container: Container,
    clock: FixedClock,
    page: PageRecord,
    storage: FakeStorage,
    telegram: FakeTelegram,
    linked_owner,
) -> None:
    reel_id = await awaiting(container, clock, page, storage)
    bot = container.telegram_bot_service()
    drop = tap(telegram, "telegram.btn_drop")
    await bot.handle_callback(tap(telegram, "telegram.btn_approve"))
    await bot.handle_callback(drop)
    assert answers(telegram)[-1] == message_for("telegram.button_used")
    assert (await reel_of(container, reel_id)).status is S.APPROVED


async def test_buttons_that_could_not_be_cleared_are_retried(
    container: Container, clock: FixedClock, page: PageRecord, storage: FakeStorage, telegram: FakeTelegram
) -> None:
    reel_id = await awaiting(container, clock, page, storage)
    messenger = container.telegram_messenger()
    original = telegram.edit_buttons

    async def broken(*args, **kwargs):  # type: ignore[no-untyped-def]
        raise RuntimeError("network down")

    telegram.edit_buttons = broken  # type: ignore[method-assign]
    await messenger.clear_buttons(reel_id)
    telegram.edit_buttons = original  # type: ignore[method-assign]
    await messenger.clear_buttons(reel_id)
    assert [c.message_id for c in telegram.calls if c.method == "edit_buttons"] == [1000]


async def test_reminders_are_recorded_so_their_buttons_can_be_cleared(
    container: Container,
    clock: FixedClock,
    page: PageRecord,
    storage: FakeStorage,
    telegram: FakeTelegram,
    linked_owner,
) -> None:
    reel_id = await awaiting(container, clock, page, storage)
    await container.notification_service().send_reminder(reel_id, missed=False)
    reminder = telegram.calls[-1]
    await container.telegram_bot_service().handle_callback(
        tap(telegram, "telegram.btn_approve", message_id=reminder.message_id or 0)
    )
    edited = {c.message_id for c in telegram.calls if c.method == "edit_buttons"}
    assert edited == {1000, reminder.message_id}


async def test_help_is_a_multi_line_message() -> None:
    assert "\n/status" in message_for("telegram.help") and "\\n" not in message_for("telegram.help")
