from http import HTTPStatus

from fastapi import APIRouter, Depends, Request, Response

from reels.auth.authenticated import Authenticated
from reels.auth.dependencies import require_permission
from reels.auth.public import public_route
from reels.constants.routes import (
    AUTH_LOGIN_PATH,
    AUTH_LOGOUT_PATH,
    AUTH_RESET_PATH,
    AUTH_RESET_REQUEST_PATH,
    ME_PATH,
    ME_TELEGRAM_LINK_PATH,
    SESSION_COOKIE_NAME,
)
from reels.container import Container
from reels.dependencies import get_container
from reels.dtos.auth import LoginDto, MeDto, ResetPasswordDto, ResetRequestDto
from reels.dtos.common import OkDto
from reels.dtos.telegram import LinkCodeDto
from reels.errors import unwrap

router = APIRouter(tags=["auth"])


@router.post(AUTH_LOGIN_PATH, response_model=MeDto, dependencies=[Depends(public_route)])
async def login(
    body: LoginDto, request: Request, response: Response, container: Container = Depends(get_container)
) -> MeDto:
    ip = request.client.host if request.client else None
    result = unwrap(
        await container.auth_service().login(body.email, body.password, ip, request.headers.get("user-agent"))
    )
    response.set_cookie(
        SESSION_COOKIE_NAME,
        result.session_token,
        max_age=result.max_age_sec,
        httponly=True,
        secure=True,
        samesite="strict",
        path="/",
    )
    return result.me


@router.post(AUTH_LOGOUT_PATH, response_model=OkDto)
async def logout(
    response: Response,
    auth: Authenticated = Depends(require_permission()),
    container: Container = Depends(get_container),
) -> OkDto:
    await container.auth_service().logout(auth)
    response.delete_cookie(SESSION_COOKIE_NAME, path="/", httponly=True, secure=True, samesite="strict")
    return OkDto()


@router.get(ME_PATH, response_model=MeDto)
async def me(
    auth: Authenticated = Depends(require_permission()), container: Container = Depends(get_container)
) -> MeDto:
    return container.auth_service().me(auth)


@router.post(AUTH_RESET_REQUEST_PATH, response_model=OkDto, dependencies=[Depends(public_route)])
async def reset_request(
    body: ResetRequestDto, request: Request, container: Container = Depends(get_container)
) -> OkDto:
    await container.auth_service().request_reset(body.email, request.client.host if request.client else None)
    return OkDto()


@router.post(AUTH_RESET_PATH, response_model=OkDto, dependencies=[Depends(public_route)])
async def reset_password(
    body: ResetPasswordDto, request: Request, container: Container = Depends(get_container)
) -> OkDto:
    ip = request.client.host if request.client else None
    unwrap(await container.auth_service().reset_password(body.token, body.password, ip))
    return OkDto()


@router.post(ME_TELEGRAM_LINK_PATH, response_model=LinkCodeDto, status_code=HTTPStatus.CREATED)
async def create_telegram_link_code(
    auth: Authenticated = Depends(require_permission()), container: Container = Depends(get_container)
) -> LinkCodeDto:
    """A one-time code to send to the bot as `/link <code>`."""
    return unwrap(await container.telegram_link_service().issue_code(auth.actor))
