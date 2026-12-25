from reels.auth.actor import Actor
from reels.constants.audit_actions import AuditAction, AuditEntity
from reels.constants.telegram import CALLBACK_PREFIX, BotCommand, UpdateKind
from reels.dtos.telegram import TelegramCallbackIn, TelegramTextIn
from reels.enums.actor_kind import ActorKind
from reels.enums.feedback_source import FeedbackSource
from reels.enums.telegram_message_kind import TelegramMessageKind
from reels.integrations.telegram.client import TelegramClient
from reels.messages import message_for
from reels.repositories.unit_of_work import UnitOfWorkFactory
from reels.result import Err
from reels.services.audit_entries import audit_entry
from reels.services.reel_service import ReelService
from reels.services.telegram_button_actions import TelegramButtonActions
from reels.services.telegram_commands import TelegramCommands
from reels.services.telegram_link_service import TelegramLinkService
from reels.services.telegram_messenger import TelegramMessenger


def parse_command(text: str) -> tuple[BotCommand | None, str, bool]:
    """(command, argument, is_command). `/status@MyBot` is `/status`; an unknown `/word` is a command we
    do not know (None, "", True); anything else is plain text."""
    stripped = text.strip()
    if not stripped.startswith("/"):
        return None, stripped, False
    head, _, rest = stripped.partition(" ")
    name = head.split("@", 1)[0].lower()
    try:
        return BotCommand(name), rest.strip(), True
    except ValueError:
        return None, "", True


class TelegramBotService:
    """Everything the bot does with an incoming update, free of any Telegram library.

    Only chats in `TELEGRAM_ALLOWED_CHAT_IDS` are answered — anything else is ignored and audited. The sender
    must be a user who linked their Telegram account; their permissions apply, as in the dashboard."""

    def __init__(
        self,
        uow_factory: UnitOfWorkFactory,
        telegram: TelegramClient,
        allowed_chat_ids: frozenset[int],
        links: TelegramLinkService,
        reels: ReelService,
        buttons: TelegramButtonActions,
        commands: TelegramCommands,
        messenger: TelegramMessenger,
    ) -> None:
        self._uow = uow_factory
        self._telegram = telegram
        self._allowed = allowed_chat_ids
        self._links = links
        self._reels = reels
        self._buttons = buttons
        self._commands = commands
        self._messenger = messenger

    async def handle_callback(self, cb: TelegramCallbackIn) -> None:
        if not cb.data.startswith(CALLBACK_PREFIX):
            return
        if not await self._chat_allowed(cb.chat_id, cb.user_id, UpdateKind.CALLBACK):
            return
        actor = await self._links.actor_for(cb.user_id)
        if actor is None:
            await self._refuse_unlinked(cb.chat_id, cb.user_id, UpdateKind.CALLBACK)
            await self._telegram.answer_callback(cb.callback_id, message_for("telegram.not_linked"))
            return
        await self._buttons.handle(actor, cb)

    async def handle_text(self, msg: TelegramTextIn) -> None:
        if not await self._chat_allowed(msg.chat_id, msg.user_id, UpdateKind.TEXT):
            return
        command, argument, is_command = parse_command(msg.text)
        if command is BotCommand.LINK:
            await self._link(msg, argument)
            return
        if command in (BotCommand.START, BotCommand.HELP):
            await self._commands.help(msg.chat_id)
            return
        actor = await self._links.actor_for(msg.user_id)
        if actor is None:
            await self._refuse_unlinked(msg.chat_id, msg.user_id, UpdateKind.TEXT)
            await self._say(msg.chat_id, "telegram.not_linked")
            return
        match command:
            case BotCommand.STATUS:
                await self._commands.status(actor, msg.chat_id)
            case BotCommand.QUEUE:
                await self._commands.queue(actor, msg.chat_id)
            case BotCommand.COMMENT:
                await self._feedback(actor, msg, argument, needs_prompt=False)
            case _ if is_command:
                await self._say(msg.chat_id, "telegram.unknown_command")
            case _:
                await self._feedback(actor, msg, argument, needs_prompt=True)

    # helpers
    async def _chat_allowed(self, chat_id: int, user_id: int, kind: UpdateKind) -> bool:
        if chat_id in self._allowed:
            return True
        await self._audit(
            Actor(kind=ActorKind.TELEGRAM),
            AuditAction.TELEGRAM_IGNORED,
            {"chat_id": chat_id, "telegram_user_id": user_id, "update": kind.value},
        )
        return False

    async def _refuse_unlinked(self, chat_id: int, user_id: int, kind: UpdateKind) -> None:
        data: dict[str, object] = {
            "chat_id": chat_id,
            "telegram_user_id": user_id,
            "update": kind.value,
            "error": "telegram.not_linked",
        }
        await self._audit(Actor(kind=ActorKind.TELEGRAM), AuditAction.TELEGRAM_REFUSED, data)

    async def _audit(self, actor: Actor, action: AuditAction, data: dict[str, object]) -> None:
        async with self._uow() as uow:
            await uow.audit.add(audit_entry(actor, action, AuditEntity.TELEGRAM, None, data))
            await uow.commit()

    async def _say(self, chat_id: int, key: str, **values: object) -> None:
        await self._telegram.send_message(chat_id, message_for(key).format(**values))

    async def _link(self, msg: TelegramTextIn, code: str) -> None:
        if not code:
            await self._say(msg.chat_id, "telegram.link.missing_code")
            return
        result = await self._links.link(code, msg.user_id, msg.chat_id)
        if isinstance(result, Err):
            await self._say(msg.chat_id, result.error_key)
            return
        await self._say(msg.chat_id, "telegram.linked", name=result.value.name)

    async def _feedback(self, actor: Actor, msg: TelegramTextIn, text: str, needs_prompt: bool) -> None:
        """A comment: the reply to a "What should change?" prompt, or `/comment <text>` replying to a reel's
        message. It becomes feedback and the reel is regenerated."""
        if msg.reply_to_message_id is None:
            await self._say(
                msg.chat_id, "telegram.reply_unknown" if needs_prompt else "telegram.comment_needs_reply"
            )
            return
        async with self._uow() as uow:
            replied = await uow.telegram_messages.get_by_message(msg.chat_id, msg.reply_to_message_id)
        wrong_kind = (
            replied is not None and needs_prompt and replied.kind is not TelegramMessageKind.CHANGES_PROMPT
        )
        if replied is None or wrong_kind:
            await self._say(
                msg.chat_id, "telegram.reply_unknown" if needs_prompt else "telegram.comment_needs_reply"
            )
            return
        result = await self._reels.comment(
            actor, replied.reel_id, replied.version, text, FeedbackSource.TELEGRAM
        )
        if isinstance(result, Err):
            await self._say(msg.chat_id, result.error_key)
            return
        await self._messenger.revoke_tokens(replied.reel_id)
        await self._messenger.clear_buttons(replied.reel_id)
        await self._say(msg.chat_id, "telegram.changes_received", title=result.value.title)
