from typing import Protocol

from reels.dtos.telegram import TelegramCallbackIn, TelegramTextIn


class BotService(Protocol):
    async def handle_callback(self, cb: TelegramCallbackIn) -> None: ...

    async def handle_text(self, msg: TelegramTextIn) -> None: ...
