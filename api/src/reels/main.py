from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
import uuid6
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import RequestResponseEndpoint

from reels.clock import SystemClock
from reels.clock_protocol import Clock
from reels.config import Settings, get_settings
from reels.constants.limits import REQUEST_ID_HEADER
from reels.constants.routes import API_PREFIX
from reels.container import Container
from reels.dtos.error import ErrorDto
from reels.errors import ApiError
from reels.logging import configure_logging
from reels.messages import message_for
from reels.routers import audit, auth, health, jobs, media, metrics, pages, plans, reels, roles, users
from reels.routers import settings as settings_router


def create_app(settings: Settings | None = None, clock: Clock | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level)
    container = Container(settings, clock or SystemClock())

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        try:
            await container.role_service().ensure_system_roles()
        except Exception:  # the database may not be up yet; /health reports it
            structlog.get_logger().warning("system_roles_not_ensured", exc_info=True)
        yield
        await container.close()

    app = FastAPI(title="ml-reels-agent", lifespan=lifespan)
    app.state.container = container

    @app.middleware("http")
    async def request_id(request: Request, call_next: RequestResponseEndpoint) -> Response:
        rid = str(uuid6.uuid7())
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=rid)
        response = await call_next(request)
        response.headers[REQUEST_ID_HEADER] = rid
        return response

    @app.exception_handler(ApiError)
    async def api_error(_: Request, error: ApiError) -> JSONResponse:
        body = ErrorDto(error_key=error.error_key, message=message_for(error.error_key))
        return JSONResponse(body.model_dump(by_alias=True), status_code=error.status_code)

    for router in (
        health.router,
        auth.router,
        users.router,
        roles.router,
        audit.router,
        pages.router,
        plans.router,
        reels.router,
        jobs.router,
        media.router,
        metrics.router,
        settings_router.router,
    ):
        app.include_router(router, prefix=API_PREFIX)
    return app


def app_factory() -> FastAPI:
    """Entry point for `uvicorn reels.main:app` (reads settings from the environment)."""
    return create_app()


app = app_factory()
