from typing import Protocol

from reels.integrations.telegram.models import Button


class TelegramClient(Protocol):
    async def send_video(
        self, chat_id: int, video: bytes, caption: str, buttons: list[list[Button]] | None
    ) -> int: ...

    async def send_message(
        self,
        chat_id: int,
        text: str,
        buttons: list[list[Button]] | None = None,
        force_reply: bool = False,
    ) -> int: ...

    async def edit_buttons(
        self, chat_id: int, message_id: int, buttons: list[list[Button]] | None
    ) -> None: ...

    async def answer_callback(self, callback_id: str, text: str | None = None) -> None: ...
