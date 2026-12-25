import uuid

import structlog

from reels.clock_protocol import Clock
from reels.enums.telegram_message_kind import TelegramMessageKind
from reels.integrations.telegram.client import TelegramClient
from reels.repositories.unit_of_work import UnitOfWorkFactory


class TelegramMessenger:
    """Remembers the messages the bot sent about a reel, so their buttons can be removed when a new version
    arrives (or the reel is approved/dropped) and a force-reply answer can be tied to its reel."""

    def __init__(self, uow_factory: UnitOfWorkFactory, clock: Clock, telegram: TelegramClient) -> None:
        self._uow = uow_factory
        self._clock = clock
        self._telegram = telegram
        self._log = structlog.get_logger()

    async def record(
        self, reel_id: uuid.UUID, version: int, chat_id: int, message_id: int, kind: TelegramMessageKind
    ) -> None:
        async with self._uow() as uow:
            await uow.telegram_messages.add(reel_id, version, chat_id, message_id, kind)
            await uow.commit()

    async def revoke_tokens(self, reel_id: uuid.UUID) -> None:
        """No button of the reel works any more (approved, dropped or sent back for changes)."""
        async with self._uow() as uow:
            await uow.approval_tokens.invalidate_for_reel(reel_id)
            await uow.commit()

    async def clear_buttons(self, reel_id: uuid.UUID, below_version: int | None = None) -> None:
        """Removes the buttons from the reel's messages still showing them (only older versions when
        `below_version` is given). A message that cannot be edited (deleted by the owner) is skipped."""
        async with self._uow() as uow:
            messages = await uow.telegram_messages.with_buttons(reel_id, below_version)
        for message in messages:
            await self.clear_message(message.chat_id, message.message_id)

    async def clear_message(self, chat_id: int, message_id: int) -> None:
        try:
            await self._telegram.edit_buttons(chat_id, message_id, None)
        except Exception:  # not marked as cleared: the next cleanup tries again
            self._log.warning("telegram_clear_buttons_failed", chat_id=chat_id, message_id=message_id)
            return
        async with self._uow() as uow:
            await uow.telegram_messages.mark_cleared(chat_id, message_id)
            await uow.commit()
