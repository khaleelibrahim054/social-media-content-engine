from datetime import timedelta

from reels.auth.actor import Actor
from reels.auth.tokens import hash_token, new_token
from reels.clock_protocol import Clock
from reels.constants.audit_actions import AuditAction, AuditEntity
from reels.constants.limits import TELEGRAM_LINK_CODE_BYTES
from reels.domain.permissions import effective_permissions
from reels.dtos.telegram import LinkCodeDto
from reels.dtos.user import UserRecord
from reels.enums.actor_kind import ActorKind
from reels.enums.user_status import UserStatus
from reels.repositories.unit_of_work import UnitOfWork, UnitOfWorkFactory
from reels.result import Err, Ok, Result
from reels.services.audit_entries import audit_entry


class TelegramLinkService:
    """Connects a Telegram account to a dashboard user (`/link <code>`) and turns a Telegram sender into the
    user's `Actor`, so the user's own permissions apply to everything done from the bot."""

    def __init__(self, uow_factory: UnitOfWorkFactory, clock: Clock, code_ttl_minutes: int) -> None:
        self._uow = uow_factory
        self._clock = clock
        self._ttl = timedelta(minutes=code_ttl_minutes)

    async def issue_code(self, actor: Actor) -> Result[LinkCodeDto]:
        """A one-time code for the signed-in user; it replaces any earlier unused code."""
        if actor.user_id is None:
            return Err("auth.forbidden")
        code = new_token(TELEGRAM_LINK_CODE_BYTES)
        expires_at = self._clock.now() + self._ttl
        async with self._uow() as uow:
            await uow.telegram_links.invalidate_all_for_user(actor.user_id)
            await uow.telegram_links.add(actor.user_id, hash_token(code), expires_at)
            await uow.audit.add(
                audit_entry(actor, AuditAction.TELEGRAM_LINK_CODE_ISSUED, AuditEntity.USER, actor.user_id)
            )
            await uow.commit()
        return Ok(LinkCodeDto(code=code, expires_at=expires_at))

    async def link(self, code: str, telegram_user_id: int, chat_id: int) -> Result[UserRecord]:
        """Consumes the code (single use, time-limited) and stores the sender's Telegram user id."""
        telegram_actor = Actor(kind=ActorKind.TELEGRAM)
        failed = {"chat_id": chat_id, "telegram_user_id": telegram_user_id}
        async with self._uow() as uow:
            record = await uow.telegram_links.get_by_hash(hash_token(code.strip()))
            user = await uow.users.get(record.user_id) if record else None
            if (
                record is None
                or user is None
                or record.used_at is not None
                or record.expires_at <= self._clock.now()
                or user.status is not UserStatus.ACTIVE
            ):
                return await self._refuse(uow, telegram_actor, "telegram.link.invalid", failed)
            holder = await uow.users.get_by_telegram_id(telegram_user_id)
            if holder is not None and holder.id != user.id:
                return await self._refuse(uow, telegram_actor, "telegram.link.already_linked", failed)
            if not await uow.telegram_links.mark_used(record.id):
                return await self._refuse(uow, telegram_actor, "telegram.link.invalid", failed)
            await uow.users.set_telegram_user_id(user.id, telegram_user_id)
            actor = Actor(kind=ActorKind.TELEGRAM, user_id=user.id)
            await uow.audit.add(
                audit_entry(actor, AuditAction.TELEGRAM_LINKED, AuditEntity.USER, user.id, failed)
            )
            await uow.commit()
        return Ok(user)

    async def actor_for(self, telegram_user_id: int) -> Actor | None:
        """The linked, active user behind a Telegram sender — with that user's current permissions."""
        async with self._uow() as uow:
            user = await uow.users.get_by_telegram_id(telegram_user_id)
            if user is None or user.status is not UserStatus.ACTIVE:
                return None
            is_owner, keys = await uow.roles.grants_for_user(user.id)
        return Actor(
            kind=ActorKind.TELEGRAM, user_id=user.id, permissions=effective_permissions(is_owner, keys)
        )

    async def _refuse(
        self, uow: UnitOfWork, actor: Actor, key: str, data: dict[str, int]
    ) -> Result[UserRecord]:
        await uow.audit.add(
            audit_entry(
                actor, AuditAction.TELEGRAM_LINK_FAILED, AuditEntity.TELEGRAM, None, {**data, "error": key}
            )
        )
        await uow.commit()
        return Err(key)
