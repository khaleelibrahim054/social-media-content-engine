from typing import Any

from telegram import Update

from reels.bot.app import build_application
from reels.bot.handlers import BotHandlers
from reels.dtos.telegram import TelegramCallbackIn, TelegramTextIn

CHAT = {"id": 42, "type": "private"}
USER = {"id": 99, "is_bot": False, "first_name": "Owner"}


class FakeService:
    def __init__(self, fail: bool = False) -> None:
        self.callbacks: list[TelegramCallbackIn] = []
        self.texts: list[TelegramTextIn] = []
        self.fail = fail

    async def handle_callback(self, cb: TelegramCallbackIn) -> None:
        self.callbacks.append(cb)
        if self.fail:
            raise RuntimeError("boom")

    async def handle_text(self, msg: TelegramTextIn) -> None:
        self.texts.append(msg)
        if self.fail:
            raise RuntimeError("boom")


def _message(message_id: int, **extra: Any) -> dict[str, Any]:
    return {"message_id": message_id, "date": 1, "chat": CHAT, "from": USER, **extra}


def _callback(data: str | None) -> Update:
    query: dict[str, Any] = {
        "id": "cb-1",
        "from": USER,
        "chat_instance": "ci",
        "message": _message(11),
    }
    if data is not None:
        query["data"] = data
    update = Update.de_json({"update_id": 1, "callback_query": query}, bot=None)
    assert update is not None
    return update


def _text(**extra: Any) -> Update:
    update = Update.de_json({"update_id": 2, "message": _message(12, **extra)}, bot=None)
    assert update is not None
    return update


async def test_callback_becomes_a_dto() -> None:
    service = FakeService()
    await BotHandlers(service).on_callback(_callback("a:abc"), None)  # type: ignore[arg-type]
    assert service.callbacks == [
        TelegramCallbackIn(chat_id=42, user_id=99, callback_id="cb-1", message_id=11, data="a:abc")
    ]


async def test_foreign_or_missing_callback_data_is_ignored() -> None:
    service = FakeService()
    handlers = BotHandlers(service)
    await handlers.on_callback(_callback("zzz:1"), None)  # type: ignore[arg-type]
    await handlers.on_callback(_callback(None), None)  # type: ignore[arg-type]
    assert service.callbacks == []


async def test_text_message_becomes_a_dto() -> None:
    service = FakeService()
    await BotHandlers(service).on_text(_text(text="hello"), None)  # type: ignore[arg-type]
    assert service.texts == [TelegramTextIn(chat_id=42, user_id=99, message_id=12, text="hello")]


async def test_command_with_reply_keeps_the_replied_message() -> None:
    service = FakeService()
    update = _text(text="/comment make it shorter", reply_to_message=_message(5))
    await BotHandlers(service).on_text(update, None)  # type: ignore[arg-type]
    assert service.texts[0].reply_to_message_id == 5 and service.texts[0].text.startswith("/comment")


async def test_update_without_text_is_ignored() -> None:
    service = FakeService()
    await BotHandlers(service).on_text(_text(), None)  # type: ignore[arg-type]
    assert service.texts == []


async def test_service_errors_never_escape() -> None:
    service = FakeService(fail=True)
    handlers = BotHandlers(service)
    await handlers.on_callback(_callback("a:abc"), None)  # type: ignore[arg-type]
    await handlers.on_text(_text(text="x"), None)  # type: ignore[arg-type]
    assert len(service.callbacks) == 1 and len(service.texts) == 1


def test_build_application_registers_handlers() -> None:
    application = build_application("123456:TEST-TOKEN", BotHandlers(FakeService()))
    registered = [type(h).__name__ for h in application.handlers[0]]
    assert registered == ["CallbackQueryHandler", "MessageHandler"]
    assert application.error_handlers
