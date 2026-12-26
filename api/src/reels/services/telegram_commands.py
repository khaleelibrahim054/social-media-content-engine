import uuid

from reels.auth.actor import Actor
from reels.constants.limits import TELEGRAM_LIST_MAX_ITEMS, TELEGRAM_TEXT_MAX_LENGTH
from reels.constants.routes import DASHBOARD_REEL_PATH
from reels.domain.timefmt import format_local
from reels.dtos.reel import ReelDto
from reels.enums.reel_status import LABELS as STATUS_LABELS
from reels.enums.reel_status import ReelStatus
from reels.integrations.telegram.client import TelegramClient
from reels.integrations.telegram.models import Button
from reels.messages import message_for
from reels.repositories.unit_of_work import UnitOfWorkFactory
from reels.result import Err
from reels.services.reel_service import ReelService

OPEN_STATUSES = tuple(s for s in ReelStatus if s not in (ReelStatus.PUBLISHED, ReelStatus.DROPPED))


class TelegramCommands:
    """The read-only commands: /status (upcoming reels per page), /queue (waiting for approval), /help."""

    def __init__(
        self,
        uow_factory: UnitOfWorkFactory,
        telegram: TelegramClient,
        reels: ReelService,
        public_base_url: str,
    ) -> None:
        self._uow = uow_factory
        self._telegram = telegram
        self._reels = reels
        self._base_url = public_base_url.rstrip("/")

    async def help(self, chat_id: int) -> None:
        await self._telegram.send_message(chat_id, message_for("telegram.help"))

    async def status(self, actor: Actor, chat_id: int) -> None:
        found = await self._reels.open_reels(actor, OPEN_STATUSES, TELEGRAM_LIST_MAX_ITEMS)
        if isinstance(found, Err):
            await self._telegram.send_message(chat_id, message_for(found.error_key))
            return
        if not found.value:
            await self._telegram.send_message(chat_id, message_for("telegram.nothing_upcoming"))
            return
        zones = await self._zones()
        lines = [message_for("telegram.status_title")]
        current_page: uuid.UUID | None = None
        for reel in sorted(found.value, key=lambda r: (r.page_name, r.scheduled_at)):
            if reel.page_id != current_page:
                current_page = reel.page_id
                lines += ["", reel.page_name]
            lines.append(self._line(reel, zones))
        await self._telegram.send_message(chat_id, "\n".join(lines)[:TELEGRAM_TEXT_MAX_LENGTH])

    async def queue(self, actor: Actor, chat_id: int) -> None:
        found = await self._reels.open_reels(actor, (ReelStatus.AWAITING_APPROVAL,), TELEGRAM_LIST_MAX_ITEMS)
        if isinstance(found, Err):
            await self._telegram.send_message(chat_id, message_for(found.error_key))
            return
        if not found.value:
            await self._telegram.send_message(chat_id, message_for("telegram.nothing_queued"))
            return
        zones = await self._zones()
        lines = [message_for("telegram.queue_title"), ""]
        lines += [self._line(r, zones) for r in found.value]
        buttons = [
            [Button(label=f"{r.title} (v{r.current_version})", url=self._url(r.id))] for r in found.value
        ]
        await self._telegram.send_message(chat_id, "\n".join(lines)[:TELEGRAM_TEXT_MAX_LENGTH], buttons)

    # helpers
    async def _zones(self) -> dict[uuid.UUID, str]:
        async with self._uow() as uow:
            return {p.id: p.timezone for p in await uow.pages.all_pages()}

    @staticmethod
    def _line(reel: ReelDto, zones: dict[uuid.UUID, str]) -> str:
        return message_for("telegram.status_line").format(
            when=format_local(reel.scheduled_at, zones.get(reel.page_id, "UTC")),
            title=reel.title,
            status=message_for(STATUS_LABELS[reel.status]),
        )

    def _url(self, reel_id: uuid.UUID) -> str:
        return self._base_url + DASHBOARD_REEL_PATH.format(reel_id=reel_id)
