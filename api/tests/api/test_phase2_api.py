import uuid

import httpx

from reels.constants.routes import API_PREFIX
from reels.container import Container
from tests.support.factories import OWNER_EMAIL, PASSWORD, make_user
from tests.support.reels import PROFILE

SPARSE_KEYS = {"about", "audience", "tone", "brand", "voice", "reel_length_sec"}


async def _login(client: httpx.AsyncClient, container: Container) -> dict[str, str]:
    await make_user(container)
    r = await client.post(f"{API_PREFIX}/auth/login", json={"email": OWNER_EMAIL, "password": PASSWORD})
    assert r.status_code == 200, r.text
    me = await client.get(f"{API_PREFIX}/me")
    return {"X-CSRF-Token": me.json()["csrfToken"]}


async def test_pages_slots_plan_reels_calendar_jobs_settings(
    client: httpx.AsyncClient, container: Container
) -> None:
    h = await _login(client, container)
    body = {"name": "[Claude QA] API", "slug": "qa-api", "profile": PROFILE}
    page = await client.post(f"{API_PREFIX}/pages", json=body, headers=h)
    assert page.status_code == 201, page.text
    pid = page.json()["id"]
    slot = await client.post(
        f"{API_PREFIX}/pages/{pid}/slots", json={"weekday": 0, "localTime": "19:30:00"}, headers=h
    )
    assert slot.status_code == 201
    item = await client.post(f"{API_PREFIX}/pages/{pid}/plan", json={"title": "idea"}, headers=h)
    assert item.status_code == 201
    assert (await client.post(f"{API_PREFIX}/pages/{pid}/plan/generate", headers=h)).status_code == 202
    assert (await client.post(f"{API_PREFIX}/pages/{pid}/plan/generate", headers=h)).status_code == 400
    reel = await client.post(f"{API_PREFIX}/reels", json={"pageId": pid, "title": "manual"}, headers=h)
    assert reel.status_code == 201 and reel.json()["status"] == "PLANNED"
    rid = reel.json()["id"]
    detail = await client.get(f"{API_PREFIX}/reels/{rid}")
    assert detail.status_code == 200 and detail.json()["timeline"][0]["action"] == "reel.created"
    bad = await client.post(f"{API_PREFIX}/reels/{rid}/approve", json={"version": 1}, headers=h)
    assert bad.status_code == 409 and bad.json()["errorKey"] == "reels.transition.illegal"
    drop = await client.post(f"{API_PREFIX}/reels/{rid}/drop", json={"reason": "test"}, headers=h)
    assert drop.status_code == 200 and drop.json()["status"] == "DROPPED"
    listing = await client.get(f"{API_PREFIX}/reels", params={"status": "DROPPED"})
    assert listing.json()["total"] == 1
    cal = await client.get(
        f"{API_PREFIX}/calendar", params={"from": "2020-01-01T00:00:00Z", "to": "2040-01-01T00:00:00Z"}
    )
    assert cal.status_code == 200
    assert (await client.get(f"{API_PREFIX}/jobs")).json()["total"] >= 1
    assert (await client.patch(f"{API_PREFIX}/settings", json={"minPlannedAhead": 5}, headers=h)).json()[
        "minPlannedAhead"
    ] == 5
    assert (
        await client.patch(f"{API_PREFIX}/settings", json={"planWeekday": 9}, headers=h)
    ).status_code == 400
    modes = await client.get(f"{API_PREFIX}/health/integrations")
    assert {m["name"] for m in modes.json()} >= {"agent", "storage"}
    raw = await client.put(
        f"{API_PREFIX}/pages/{pid}/assets/logo.png",
        content=b"png",
        headers={**h, "Content-Type": "image/png"},
    )
    assert raw.status_code == 200 and raw.json()["name"] == "logo.png"


async def test_routes_need_a_session_and_csrf(client: httpx.AsyncClient, container: Container) -> None:
    assert (await client.get(f"{API_PREFIX}/pages")).status_code == 401
    await _login(client, container)
    assert (await client.post(f"{API_PREFIX}/pages", json={})).status_code == 403


async def test_page_profile_is_camel_case_on_the_wire_and_complete(
    client: httpx.AsyncClient, container: Container
) -> None:
    """The dashboard sends and reads camelCase; the stored profile stays snake_case for the runtime agent; a
    stored profile without optional fields (as the seed scenarios write it) comes back with every default."""
    h = await _login(client, container)
    sent = {
        "about": "Bakery",
        "audience": "Families",
        "tone": "warm",
        "allowManglishWords": False,
        "brand": {"primary": "#112233", "secondary": "#445566", "font": "Manjari"},
        "voice": {"name": "Thara", "defaultEmotion": "happy", "style": None},
        "reelLengthSec": {"min": 20, "max": 40},
    }
    created = await client.post(
        f"{API_PREFIX}/pages",
        json={"name": "[Claude QA] Wire", "slug": "qa-wire", "profile": sent},
        headers=h,
    )
    assert created.status_code == 201, created.text
    profile = created.json()["profile"]
    assert profile["allowManglishWords"] is False and profile["voice"]["defaultEmotion"] == "happy"
    assert profile["reelLengthSec"] == {"min": 20, "max": 40}
    assert profile["contentPillars"] == [] and profile["doNot"] == [] and profile["assets"] == []
    async with container.unit_of_work() as uow:
        stored = await uow.pages.get(uuid.UUID(created.json()["id"]))
    assert stored is not None
    assert (
        stored.profile["allow_manglish_words"] is False
        and stored.profile["voice"]["default_emotion"] == "happy"
    )
    async with container.unit_of_work() as uow:
        await uow.pages.update(stored.id, profile={k: v for k, v in PROFILE.items() if k in SPARSE_KEYS})
        await uow.commit()
    again = await client.get(f"{API_PREFIX}/pages/{stored.id}")
    assert again.status_code == 200
    assert again.json()["profile"]["hashtagsBase"] == [] and again.json()["profile"]["cta"] == ""
