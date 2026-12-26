from datetime import datetime

from reels.dtos.base import CamelModel


class TelegramCallbackIn(CamelModel):
    """A button tap, as the bot adapter hands it to the services."""

    chat_id: int
    user_id: int
    callback_id: str
    message_id: int
    data: str


class TelegramTextIn(CamelModel):
    """A text message (or command) from an allowed or unknown chat."""

    chat_id: int
    user_id: int
    message_id: int
    text: str
    reply_to_message_id: int | None = None


class LinkCodeDto(CamelModel):
    code: str
    expires_at: datetime
