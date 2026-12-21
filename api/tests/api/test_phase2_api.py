import httpx

from reels.constants.routes import API_PREFIX
from reels.container import Container
from tests.support.factories import OWNER_EMAIL, PASSWORD, make_user
from tests.support.reels import PROFILE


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
