"""Fake Telegram updates and helpers for bot service tests."""

from reels.container import Container
from reels.dtos.telegram import TelegramCallbackIn, TelegramTextIn
from reels.integrations.telegram.fake import FakeTelegram
from reels.integrations.telegram.models import Button
from reels.messages import message_for

CHAT = 4242
TG_USER = 777
_counter = {"n": 0}


def callback(
    data: str, message_id: int = 1000, chat_id: int = CHAT, user_id: int = TG_USER
) -> TelegramCallbackIn:
    _counter["n"] += 1
    return TelegramCallbackIn(
        chat_id=chat_id, user_id=user_id, callback_id=f"cb{_counter['n']}", message_id=message_id, data=data
    )


def text(
    body: str, reply_to: int | None = None, chat_id: int = CHAT, user_id: int = TG_USER
) -> TelegramTextIn:
    _counter["n"] += 1
    return TelegramTextIn(
        chat_id=chat_id,
        user_id=user_id,
        message_id=5000 + _counter["n"],
        text=body,
        reply_to_message_id=reply_to,
    )


def find_button(telegram: FakeTelegram, label_key: str) -> Button:
    """The newest button with that label among everything the fake bot sent."""
    label = message_for(label_key)
    for call in reversed(telegram.calls):
        for row in call.buttons or []:
            for button in row:
                if button.label == label:
                    return button
    raise AssertionError(f"no button {label!r} was sent")


def tap(telegram: FakeTelegram, label_key: str, message_id: int = 1000) -> TelegramCallbackIn:
    button = find_button(telegram, label_key)
    assert button.data is not None
    return callback(button.data, message_id)


def sent_texts(telegram: FakeTelegram) -> list[str]:
    return [c.text or "" for c in telegram.calls if c.method in ("send_message", "send_video")]


def answers(telegram: FakeTelegram) -> list[str | None]:
    return [c.text for c in telegram.calls if c.method == "answer_callback"]


async def link_telegram(container: Container, user_id, telegram_user_id: int = TG_USER) -> None:  # type: ignore[no-untyped-def]
    async with container.unit_of_work() as uow:
        await uow.users.set_telegram_user_id(user_id, telegram_user_id)
        await uow.commit()
