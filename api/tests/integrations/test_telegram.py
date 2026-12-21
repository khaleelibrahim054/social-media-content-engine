from reels.integrations.telegram.fake import FakeTelegram
from reels.integrations.telegram.models import Button


async def test_records_calls_and_ids() -> None:
    tg = FakeTelegram()
    kb = [[Button("Approve", data="tok")]]
    a = await tg.send_video(1, b"123", "cap", kb)
    b = await tg.send_message(1, "hi", force_reply=True)
    await tg.edit_buttons(1, a, None)
    await tg.answer_callback("cb", "ok")
    assert (a, b) == (1000, 1001)
    assert [c.method for c in tg.calls] == ["send_video", "send_message", "edit_buttons", "answer_callback"]
    assert tg.calls[0].video_size == 3 and tg.calls[0].text == "cap" and tg.calls[0].buttons == kb
    assert tg.calls[2].message_id == 1000
    assert tg.calls[3].text == "ok"
