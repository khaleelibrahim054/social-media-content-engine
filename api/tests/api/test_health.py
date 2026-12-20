import httpx

from reels.config import Settings
from reels.constants.limits import REQUEST_ID_HEADER
from reels.main import create_app
from tests.support.fixed_clock import FixedClock


async def test_health_is_ok_when_the_database_answers(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response.headers[REQUEST_ID_HEADER]


async def test_health_reports_503_when_the_database_is_down(settings: Settings, clock: FixedClock) -> None:
    broken = settings.model_copy(update={"database_url": "postgresql+asyncpg://nobody:x@127.0.0.1:1/none"})
    app = create_app(broken, clock)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as http:
        response = await http.get("/api/v1/health")
    await app.state.container.close()
    assert response.status_code == 503
    assert response.json() == {"status": "error"}
