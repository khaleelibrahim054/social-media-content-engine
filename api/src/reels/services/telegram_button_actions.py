import uuid
from datetime import datetime, timedelta

from reels.auth.actor import Actor
from reels.clock_protocol import Clock
from reels.constants.audit_actions import AuditAction, AuditEntity
from reels.constants.limits import RESCHEDULE_SHIFT_DAYS
from reels.constants.permissions import Permission
from reels.constants.routes import DASHBOARD_REEL_PATH
from reels.constants.telegram import CALLBACK_PREFIX
from reels.domain.timefmt import format_local
from reels.dtos.reel import ReelDto
from reels.dtos.telegram import TelegramCallbackIn
from reels.enums.approval_action import ApprovalAction
from reels.enums.reel_status import ReelStatus
from reels.enums.telegram_message_kind import TelegramMessageKind
from reels.integrations.telegram.client import TelegramClient
from reels.integrations.telegram.models import Button
from reels.messages import message_for
from reels.repositories.approval_token_repository import ApprovalTokenRecord
from reels.repositories.reel_repository import ReelRecord
from reels.repositories.unit_of_work import UnitOfWork, UnitOfWorkFactory
from reels.result import Err, Ok, Result
from reels.services.approval_buttons import ApprovalButtons
from reels.services.audit_entries import audit_entry
from reels.services.reel_service import ReelService
from reels.services.telegram_messenger import TelegramMessenger

STALE = "reels.approve.stale_version"


class TelegramButtonActions:
    """What a button tap does. The token is checked first (known, unused, unexpired, for the reel's *current*
    version), then consumed, then the same `ReelService` method the dashboard uses runs as the linked user.
    Every refusal is answered on the button and audited."""

    def __init__(
        self,
        uow_factory: UnitOfWorkFactory,
        clock: Clock,
        telegram: TelegramClient,
        reels: ReelService,
        buttons: ApprovalButtons,
        messenger: TelegramMessenger,
        public_base_url: str,
    ) -> None:
        self._uow = uow_factory
        self._clock = clock
        self._telegram = telegram
        self._reels = reels
        self._buttons = buttons
        self._messenger = messenger
        self._base_url = public_base_url.rstrip("/")

    async def handle(self, actor: Actor, cb: TelegramCallbackIn) -> None:
        token_value = cb.data.removeprefix(CALLBACK_PREFIX)
        async with self._uow() as uow:
            token = await uow.approval_tokens.get(token_value)
            reel = await uow.reels.get(token.reel_id) if token else None
            problem = self._token_problem(token, reel)
            if problem is not None or token is None or reel is None:
                key = problem or "telegram.button_unknown"
                await self._audit_refusal(uow, actor, reel, token, key)
                await uow.commit()
                await self._telegram.answer_callback(cb.callback_id, message_for(key))
                return
            if not await uow.approval_tokens.mark_used(token.token):  # a double tap loses the race here
                await uow.commit()
                await self._telegram.answer_callback(cb.callback_id, message_for("telegram.button_used"))
                return
            await uow.commit()
        result = await self._run(actor, cb, token, reel)
        if isinstance(result, Err):
            await self._refused(actor, reel, token, result.error_key)
        await self._telegram.answer_callback(
            cb.callback_id, message_for(result.error_key) if isinstance(result, Err) else None
        )

    # helpers
    async def _refused(self, actor: Actor, reel: ReelRecord, token: ApprovalTokenRecord, key: str) -> None:
        """The action was refused: the button keeps working (the token is given back), and a missing
        permission is audited here (the other refusals are audited by the service that made them)."""
        async with self._uow() as uow:
            await uow.approval_tokens.release(token.token)
            if key == "auth.forbidden":
                await self._audit_refusal(uow, actor, reel, token, key)
            await uow.commit()

    def _token_problem(self, token: ApprovalTokenRecord | None, reel: ReelRecord | None) -> str | None:
        if token is None or reel is None:
            return "telegram.button_unknown"
        if token.used_at is not None:
            return "telegram.button_used"
        if token.expires_at <= self._clock.now():
            return "telegram.button_expired"
        if token.version != reel.current_version:
            return STALE  # a button of an older version never acts on the newer one
        return None

    async def _audit_refusal(
        self,
        uow: UnitOfWork,
        actor: Actor,
        reel: ReelRecord | None,
        token: ApprovalTokenRecord | None,
        key: str,
    ) -> None:
        data = {
            "error": key,
            "action": token.action.value if token else None,
            "version": token.version if token else None,
        }
        entity_id = reel.id if reel else None
        entity = AuditEntity.REEL if reel else AuditEntity.TELEGRAM
        await uow.audit.add(audit_entry(actor, AuditAction.REEL_REFUSED, entity, entity_id, data))

    async def _run(
        self, actor: Actor, cb: TelegramCallbackIn, token: ApprovalTokenRecord, reel: ReelRecord
    ) -> Result[None]:
        chat = cb.chat_id
        match token.action:
            case ApprovalAction.APPROVE:
                result = await self._reels.approve(actor, reel.id, token.version)
                if isinstance(result, Err):
                    return result
                await self._messenger.revoke_tokens(reel.id)
                await self._messenger.clear_buttons(reel.id)
                when = await self._local(result.value)
                await self._say(chat, "telegram.approved", title=reel.title, version=token.version, when=when)
            case ApprovalAction.CHANGES:
                return await self._ask_for_changes(actor, chat, reel, token.version)
            case ApprovalAction.RESCHEDULE:
                return await self._reschedule_menu(actor, chat, reel)
            case ApprovalAction.NEXT_FREE_SLOT:
                return await self._reschedule(actor, cb, reel, None)
            case ApprovalAction.PLUS_ONE_DAY:
                base = max(reel.scheduled_at, self._clock.now())
                return await self._reschedule(actor, cb, reel, base + timedelta(days=RESCHEDULE_SHIFT_DAYS))
            case ApprovalAction.DROP:
                dropped = await self._reels.drop(actor, reel.id, message_for("telegram.drop_reason"))
                if isinstance(dropped, Err):
                    return dropped
                await self._messenger.revoke_tokens(reel.id)
                await self._messenger.clear_buttons(reel.id)
                await self._say(chat, "telegram.dropped", title=reel.title)
        return Ok(None)

    async def _ask_for_changes(
        self, actor: Actor, chat_id: int, reel: ReelRecord, version: int
    ) -> Result[None]:
        if not actor.can(Permission.REELS_COMMENT):
            return Err("auth.forbidden")
        if reel.status is not ReelStatus.AWAITING_APPROVAL:
            return Err("reels.transition.illegal")
        prompt = await self._telegram.send_message(
            chat_id, message_for("telegram.changes_prompt").format(version=version), force_reply=True
        )
        await self._messenger.record(reel.id, version, chat_id, prompt, TelegramMessageKind.CHANGES_PROMPT)
        return Ok(None)

    async def _reschedule_menu(self, actor: Actor, chat_id: int, reel: ReelRecord) -> Result[None]:
        if not actor.can(Permission.REELS_RESCHEDULE):
            return Err("auth.forbidden")
        async with self._uow() as uow:
            rows = await self._buttons.build(
                uow,
                reel,
                [
                    [
                        ("telegram.btn_next_slot", ApprovalAction.NEXT_FREE_SLOT),
                        ("telegram.btn_plus_one_day", ApprovalAction.PLUS_ONE_DAY),
                    ]
                ],
            )
            await uow.commit()
        rows.append([Button(label=message_for("telegram.btn_dashboard"), url=self._dashboard_url(reel.id))])
        text = message_for("telegram.reschedule_menu").format(title=reel.title)
        sent = await self._telegram.send_message(chat_id, text, rows)
        await self._messenger.record(
            reel.id, reel.current_version, chat_id, sent, TelegramMessageKind.RESCHEDULE_MENU
        )
        return Ok(None)

    async def _reschedule(
        self, actor: Actor, cb: TelegramCallbackIn, reel: ReelRecord, target: datetime | None
    ) -> Result[None]:
        result = await self._reels.reschedule(actor, reel.id, target, target is None)
        if isinstance(result, Err):
            return result
        await self._messenger.clear_message(cb.chat_id, cb.message_id)
        await self._say(
            cb.chat_id, "telegram.rescheduled", title=reel.title, when=await self._local(result.value)
        )
        return Ok(None)

    async def _local(self, reel: ReelDto) -> str:
        async with self._uow() as uow:
            page = await uow.pages.get(reel.page_id)
        return format_local(reel.scheduled_at, page.timezone if page else "UTC")

    async def _say(self, chat_id: int, key: str, **values: object) -> None:
        await self._telegram.send_message(chat_id, message_for(key).format(**values))

    def _dashboard_url(self, reel_id: uuid.UUID) -> str:
        return self._base_url + DASHBOARD_REEL_PATH.format(reel_id=reel_id)
