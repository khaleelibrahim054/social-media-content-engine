import structlog
from telegram import Update
from telegram.ext import ContextTypes

from reels.bot.bot_service import BotService
from reels.constants.telegram import CALLBACK_PREFIX
from reels.dtos.telegram import TelegramCallbackIn, TelegramTextIn

log = structlog.get_logger(__name__)


class BotHandlers:
    def __init__(self, service: BotService) -> None:
        self._service = service

    async def on_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        query = update.callback_query
        if query is None or query.message is None or not query.data:
            return
        if not query.data.startswith(CALLBACK_PREFIX):
            return
        cb = TelegramCallbackIn(
            chat_id=query.message.chat_id,
            user_id=query.from_user.id,
            callback_id=query.id,
            message_id=query.message.message_id,
            data=query.data,
        )
        try:
            await self._service.handle_callback(cb)
        except Exception:
            log.exception("bot.callback_failed")

    async def on_text(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        message = update.message
        user = update.effective_user
        if message is None or user is None or not message.text:
            return
        reply_to = message.reply_to_message
        msg = TelegramTextIn(
            chat_id=message.chat_id,
            user_id=user.id,
            message_id=message.message_id,
            text=message.text,
            reply_to_message_id=reply_to.message_id if reply_to else None,
        )
        try:
            await self._service.handle_text(msg)
        except Exception:
            log.exception("bot.text_failed")

    async def on_error(self, update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
        log.error("bot.update_error", error=str(context.error), exc_info=context.error)
