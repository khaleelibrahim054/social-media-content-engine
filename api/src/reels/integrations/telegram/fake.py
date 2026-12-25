from dataclasses import dataclass

from reels.integrations.telegram.models import Button


@dataclass
class TelegramCall:
    method: str
    chat_id: int | None = None
    text: str | None = None
    buttons: list[list[Button]] | None = None
    message_id: int | None = None
    video_size: int | None = None
    force_reply: bool = False
    callback_id: str | None = None


class FakeTelegram:
    def __init__(self) -> None:
        self.calls: list[TelegramCall] = []
        self._next_id = 1000

    def _new_id(self) -> int:
        message_id = self._next_id
        self._next_id += 1
        return message_id

    async def send_video(
        self, chat_id: int, video: bytes, caption: str, buttons: list[list[Button]] | None
    ) -> int:
        message_id = self._new_id()
        self.calls.append(
            TelegramCall("send_video", chat_id, caption, buttons, message_id, video_size=len(video))
        )
        return message_id

    async def send_message(
        self,
        chat_id: int,
        text: str,
        buttons: list[list[Button]] | None = None,
        force_reply: bool = False,
    ) -> int:
        message_id = self._new_id()
        self.calls.append(
            TelegramCall("send_message", chat_id, text, buttons, message_id, force_reply=force_reply)
        )
        return message_id

    async def edit_buttons(self, chat_id: int, message_id: int, buttons: list[list[Button]] | None) -> None:
        self.calls.append(TelegramCall("edit_buttons", chat_id, None, buttons, message_id))

    async def answer_callback(self, callback_id: str, text: str | None = None) -> None:
        self.calls.append(TelegramCall("answer_callback", None, text, callback_id=callback_id))
