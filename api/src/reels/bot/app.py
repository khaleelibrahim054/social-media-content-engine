import asyncio

from telegram.ext import Application, CallbackQueryHandler, MessageHandler, filters

from reels.bot.handlers import BotHandlers
from reels.constants.telegram_api import POLLING_UPDATES


def build_application(token: str, handlers: BotHandlers) -> Application:  # type: ignore[type-arg]
    application = Application.builder().token(token).build()
    application.add_handler(CallbackQueryHandler(handlers.on_callback))
    application.add_handler(MessageHandler(filters.TEXT, handlers.on_text))
    application.add_error_handler(handlers.on_error)
    return application


async def run_polling(application: Application, stop: asyncio.Event) -> None:  # type: ignore[type-arg]
    async with application:
        await application.start()
        assert application.updater is not None
        await application.updater.start_polling(allowed_updates=list(POLLING_UPDATES))
        await stop.wait()
        await application.updater.stop()
        await application.stop()
