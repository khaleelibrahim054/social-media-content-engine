import secrets
import uuid
from datetime import timedelta

from reels.clock_protocol import Clock
from reels.constants.limits import APPROVAL_TOKEN_LENGTH, ERROR_TEXT_MAX_LENGTH, TELEGRAM_CAPTION_MAX_LENGTH
from reels.constants.routes import DASHBOARD_REEL_PATH
from reels.domain.timefmt import format_local
from reels.enums.approval_action import ApprovalAction
from reels.enums.job_type import JobType
from reels.enums.reel_status import ReelStatus
from reels.integrations.storage.client import StorageClient
from reels.integrations.telegram.client import TelegramClient
from reels.integrations.telegram.models import Button
from reels.messages import message_for
from reels.repositories.page_repository import PageRecord
from reels.repositories.reel_repository import ReelRecord
from reels.repositories.unit_of_work import UnitOfWork, UnitOfWorkFactory
from reels.result import Err, Ok, Result

CALLBACK_PREFIX = "a:"


class NotificationService:
    """Messages to the page's Telegram chat: the approval request, reminders and failure alerts. Buttons carry
    only `a:<token>`; the token maps to (reel, version, action) in the database."""

    def __init__(
        self,
        uow_factory: UnitOfWorkFactory,
        clock: Clock,
        telegram: TelegramClient,
        storage: StorageClient,
        public_base_url: str,
        token_ttl_hours: int,
    ) -> None:
        self._uow = uow_factory
        self._clock = clock
        self._telegram = telegram
        self._storage = storage
        self._base_url = public_base_url.rstrip("/")
        self._token_ttl = timedelta(hours=token_ttl_hours)

    async def notify_approval(self, reel_id: uuid.UUID, version: int) -> Result[None]:
        """Sends the video (text only while no render exists) with Approve, Changes, Reschedule, Drop."""
        async with self._uow() as uow:
            found = await self._load(uow, reel_id)
            if isinstance(found, Err):
                return found
            reel, page = found.value
            if reel.status is not ReelStatus.AWAITING_APPROVAL or reel.current_version != version:
                return Err("notify.skipped")
            stored = await uow.reels.get_version(reel_id, version)
            assert stored is not None
            buttons = await self._buttons(
                uow,
                reel,
                [
                    [
                        ("telegram.btn_approve", ApprovalAction.APPROVE),
                        ("telegram.btn_changes", ApprovalAction.CHANGES),
                    ],
                    [
                        ("telegram.btn_reschedule", ApprovalAction.RESCHEDULE),
                        ("telegram.btn_drop", ApprovalAction.DROP),
                    ],
                ],
            )
            await uow.commit()
        text = self._caption(
            reel,
            page,
            version,
            stored.caption,
            stored.hashtags,
            stored.changes_summary,
            stored.check_problems,
        )
        chat_id = page.telegram_chat_id
        assert chat_id is not None
        key = stored.preview_key or stored.video_key
        if key:
            await self._telegram.send_video(chat_id, await self._storage.get(key), text, buttons)
        else:
            await self._telegram.send_message(chat_id, text, buttons)
        return Ok(None)

    async def send_reminder(self, reel_id: uuid.UUID, missed: bool) -> Result[None]:
        async with self._uow() as uow:
            found = await self._load(uow, reel_id)
            if isinstance(found, Err):
                return found
            reel, page = found.value
            if reel.status not in (ReelStatus.AWAITING_APPROVAL, ReelStatus.CHANGES_REQUESTED):
                return Err("notify.skipped")
            when = format_local(reel.scheduled_at, page.timezone)
            if missed:
                text = message_for("telegram.reminder_missed").format(
                    title=reel.title, page=page.name, when=when
                )
                rows = [
                    [("telegram.btn_next_slot", ApprovalAction.NEXT_FREE_SLOT)],
                    [("telegram.btn_drop", ApprovalAction.DROP)],
                ]
            else:
                text = message_for("telegram.reminder_upcoming").format(
                    title=reel.title, page=page.name, when=when
                )
                rows = [
                    [
                        ("telegram.btn_approve", ApprovalAction.APPROVE),
                        ("telegram.btn_changes", ApprovalAction.CHANGES),
                    ]
                ]
            buttons = await self._buttons(uow, reel, rows)
            buttons.append(
                [Button(label=message_for("telegram.btn_dashboard"), url=self._dashboard_url(reel_id))]
            )
            await uow.commit()
        chat_id = page.telegram_chat_id
        assert chat_id is not None
        await self._telegram.send_message(chat_id, text, buttons)
        async with self._uow() as uow:  # only now does the scheduler count the reminder as sent
            await uow.reels.update(reel_id, reminder_sent_at=self._clock.now())
            await uow.commit()
        return Ok(None)

    async def alert_failure(self, reel_id: uuid.UUID, error: str) -> Result[None]:
        """Tells the page's chat that a reel failed (after its job ran out of attempts)."""
        async with self._uow() as uow:
            found = await self._load(uow, reel_id)
            if isinstance(found, Err):
                return found
            reel, page = found.value
        text = message_for("telegram.failure").format(
            title=reel.title, page=page.name, error=error[:ERROR_TEXT_MAX_LENGTH]
        )
        chat_id = page.telegram_chat_id
        assert chat_id is not None
        buttons = [[Button(label=message_for("telegram.btn_dashboard"), url=self._dashboard_url(reel_id))]]
        await self._telegram.send_message(chat_id, text, buttons)
        return Ok(None)

    async def alert_page(self, page_id: uuid.UUID, job_type: JobType, error: str) -> Result[None]:
        """Tells a page's chat that a background job (token refresh, planning) failed for good."""
        async with self._uow() as uow:
            page = await uow.pages.get(page_id)
        if page is None or page.telegram_chat_id is None:
            return Err("notify.no_chat")
        text = message_for("telegram.job_failure").format(
            job=job_type.value, page=page.name, error=error[:ERROR_TEXT_MAX_LENGTH]
        )
        await self._telegram.send_message(page.telegram_chat_id, text)
        return Ok(None)

    # helpers
    async def _load(self, uow: UnitOfWork, reel_id: uuid.UUID) -> Result[tuple[ReelRecord, PageRecord]]:
        reel = await uow.reels.get(reel_id)
        if reel is None:
            return Err("reels.not_found")
        page = await uow.pages.get(reel.page_id)
        if page is None:
            return Err("pages.not_found")
        if page.telegram_chat_id is None:
            return Err("notify.no_chat")
        return Ok((reel, page))

    async def _buttons(
        self, uow: UnitOfWork, reel: ReelRecord, rows: list[list[tuple[str, ApprovalAction]]]
    ) -> list[list[Button]]:
        expires = self._clock.now() + self._token_ttl
        out: list[list[Button]] = []
        for row in rows:
            buttons: list[Button] = []
            for label_key, action in row:
                token = secrets.token_urlsafe(APPROVAL_TOKEN_LENGTH)[:APPROVAL_TOKEN_LENGTH]
                await uow.approval_tokens.add(token, reel.id, reel.current_version, action, expires)
                buttons.append(Button(label=message_for(label_key), data=f"{CALLBACK_PREFIX}{token}"))
            out.append(buttons)
        return out

    def _dashboard_url(self, reel_id: uuid.UUID) -> str:
        return self._base_url + DASHBOARD_REEL_PATH.format(reel_id=reel_id)

    @staticmethod
    def _caption(
        reel: ReelRecord,
        page: PageRecord,
        version: int,
        caption: str,
        hashtags: list[str],
        changes: str | None,
        problems: list[str],
    ) -> str:
        lines = [
            message_for("telegram.approval_title").format(title=reel.title, page=page.name, version=version),
            message_for("telegram.approval_when").format(when=format_local(reel.scheduled_at, page.timezone)),
            "",
            caption,
            " ".join(hashtags),
        ]
        if changes:
            lines += ["", message_for("telegram.approval_changes").format(changes=changes)]
        if problems:
            lines += ["", message_for("telegram.approval_problems").format(problems="; ".join(problems))]
        return "\n".join(lines).strip()[:TELEGRAM_CAPTION_MAX_LENGTH]
