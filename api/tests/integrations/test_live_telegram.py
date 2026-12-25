import json
from typing import Any
from urllib.parse import parse_qs

import httpx
import pytest
import respx
from telegram.error import BadRequest

from reels.integrations.telegram.live import LiveTelegram
from reels.integrations.telegram.models import Button

TOKEN = "123456:TEST-TOKEN"
BASE = f"https://api.telegram.org/bot{TOKEN}"
CHAT = 42
ROWS = [
    [Button("Approve", data="a:x"), Button("Open", url="https://example.com/r")],
    [Button("No", data="a:y")],
]


def _ok(result: object) -> httpx.Response:
    return httpx.Response(200, json={"ok": True, "result": result})


def _message(message_id: int) -> dict[str, object]:
    return {"message_id": message_id, "date": 1, "chat": {"id": CHAT, "type": "private"}}


def _form(route: respx.Route) -> dict[str, str]:
    return {k: v[0] for k, v in parse_qs(route.calls.last.request.content.decode()).items()}


def _markup(route: respx.Route) -> dict[str, Any]:
    form = _form(route)
    return json.loads(form["reply_markup"]) if "reply_markup" in form else {}


@respx.mock
async def test_send_message_with_keyboard() -> None:
    route = respx.post(f"{BASE}/sendMessage").mock(return_value=_ok(_message(7)))
    assert await LiveTelegram(TOKEN).send_message(CHAT, "hi", ROWS) == 7
    payload = _form(route)
    keyboard = _markup(route)["inline_keyboard"]
    assert keyboard[0][0] == {"text": "Approve", "callback_data": "a:x"}
    assert keyboard[0][1] == {"text": "Open", "url": "https://example.com/r"}
    assert keyboard[1][0]["callback_data"] == "a:y" and payload["text"] == "hi"


@respx.mock
async def test_send_message_force_reply_payload() -> None:
    route = respx.post(f"{BASE}/sendMessage").mock(return_value=_ok(_message(8)))
    assert await LiveTelegram(TOKEN).send_message(CHAT, "why?", force_reply=True) == 8
    assert _markup(route) == {
        "force_reply": True,
        "selective": False,
    }


@respx.mock
async def test_send_video_streams_with_caption_and_keyboard() -> None:
    route = respx.post(f"{BASE}/sendVideo").mock(return_value=_ok(_message(9)))
    assert await LiveTelegram(TOKEN).send_video(CHAT, b"video-bytes", "cap", ROWS) == 9
    body = route.calls.last.request.content
    assert b"video-bytes" in body and b"cap" in body
    assert b'name="supports_streaming"' in body and b"callback_data" in body


@respx.mock
async def test_edit_buttons_sets_and_removes_the_keyboard() -> None:
    route = respx.post(f"{BASE}/editMessageReplyMarkup").mock(return_value=_ok(True))
    client = LiveTelegram(TOKEN)
    await client.edit_buttons(CHAT, 5, ROWS)
    assert _form(route)["message_id"] == "5" and _markup(route)["inline_keyboard"][0][0]["text"] == "Approve"
    await client.edit_buttons(CHAT, 5, None)
    assert not _markup(route)


@respx.mock
async def test_edit_buttons_swallows_message_not_modified() -> None:
    respx.post(f"{BASE}/editMessageReplyMarkup").mock(
        return_value=httpx.Response(
            400, json={"ok": False, "error_code": 400, "description": "Bad Request: message is not modified"}
        )
    )
    await LiveTelegram(TOKEN).edit_buttons(CHAT, 5, None)


@respx.mock
async def test_other_api_errors_propagate() -> None:
    respx.post(f"{BASE}/editMessageReplyMarkup").mock(
        return_value=httpx.Response(
            400,
            json={"ok": False, "error_code": 400, "description": "Bad Request: message to edit not found"},
        )
    )
    with pytest.raises(BadRequest):
        await LiveTelegram(TOKEN).edit_buttons(CHAT, 5, None)


@respx.mock
async def test_answer_callback() -> None:
    route = respx.post(f"{BASE}/answerCallbackQuery").mock(return_value=_ok(True))
    await LiveTelegram(TOKEN).answer_callback("cb1", "Done")
    payload = _form(route)
    assert payload["callback_query_id"] == "cb1" and payload["text"] == "Done"
