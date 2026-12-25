from io import BytesIO

from telegram import Bot, ForceReply, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.error import BadRequest

from reels.constants.telegram_api import NOT_MODIFIED_MARKER
from reels.integrations.telegram.models import Button


def _keyboard(buttons: list[list[Button]] | None) -> InlineKeyboardMarkup | None:
    if not buttons:
        return None
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton(b.label, callback_data=b.data, url=b.url) for b in row] for row in buttons]
    )


class LiveTelegram:
    def __init__(self, token: str) -> None:
        self._bot = Bot(token)

    async def send_video(
        self, chat_id: int, video: bytes, caption: str, buttons: list[list[Button]] | None
    ) -> int:
        message = await self._bot.send_video(
            chat_id=chat_id,
            video=BytesIO(video),
            caption=caption,
            supports_streaming=True,
            reply_markup=_keyboard(buttons),
        )
        return message.message_id

    async def send_message(
        self,
        chat_id: int,
        text: str,
        buttons: list[list[Button]] | None = None,
        force_reply: bool = False,
    ) -> int:
        markup: InlineKeyboardMarkup | ForceReply | None = _keyboard(buttons)
        if force_reply:
            markup = ForceReply(selective=False, input_field_placeholder=None)
        message = await self._bot.send_message(chat_id=chat_id, text=text, reply_markup=markup)
        return message.message_id

    async def edit_buttons(self, chat_id: int, message_id: int, buttons: list[list[Button]] | None) -> None:
        try:
            await self._bot.edit_message_reply_markup(
                chat_id=chat_id, message_id=message_id, reply_markup=_keyboard(buttons)
            )
        except BadRequest as error:
            if NOT_MODIFIED_MARKER not in str(error).lower():
                raise

    async def answer_callback(self, callback_id: str, text: str | None = None) -> None:
        await self._bot.answer_callback_query(callback_query_id=callback_id, text=text)
