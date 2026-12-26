import uuid
from http import HTTPStatus

from fastapi import APIRouter, Depends

from reels.auth.authenticated import Authenticated
from reels.auth.dependencies import require_permission
from reels.constants.permissions import Permission
from reels.constants.routes import (
    USER_DISABLE_PATH,
    USER_ENABLE_PATH,
    USER_PATH,
    USER_RESET_LINK_PATH,
    USERS_PATH,
)
from reels.container import Container
from reels.dependencies import get_container
from reels.dtos.user import DisableUserDto, ResetLinkDto, UserCreateDto, UserDto, UserUpdateDto
from reels.errors import ApiError, unwrap

router = APIRouter(tags=["users"])


@router.get(
    USERS_PATH,
    response_model=list[UserDto],
    dependencies=[Depends(require_permission(Permission.USERS_MANAGE))],
)
async def list_users(container: Container = Depends(get_container)) -> list[UserDto]:
    return await container.user_service().list_users()


@router.post(USERS_PATH, response_model=ResetLinkDto, status_code=HTTPStatus.CREATED)
async def create_user(
    body: UserCreateDto,
    auth: Authenticated = Depends(require_permission(Permission.USERS_MANAGE)),
    container: Container = Depends(get_container),
) -> ResetLinkDto:
    return unwrap(await container.user_service().create(auth.actor, body))


@router.get(
    USER_PATH, response_model=UserDto, dependencies=[Depends(require_permission(Permission.USERS_MANAGE))]
)
async def get_user(user_id: uuid.UUID, container: Container = Depends(get_container)) -> UserDto:
    user = await container.user_service().get_user(user_id)
    if user is None:
        raise ApiError(error_key="users.not_found")
    return user


@router.patch(USER_PATH, response_model=UserDto)
async def update_user(
    user_id: uuid.UUID,
    body: UserUpdateDto,
    auth: Authenticated = Depends(require_permission(Permission.USERS_MANAGE)),
    container: Container = Depends(get_container),
) -> UserDto:
    return unwrap(await container.user_service().update(auth.actor, user_id, body))


@router.post(USER_DISABLE_PATH, response_model=UserDto)
async def disable_user(
    user_id: uuid.UUID,
    body: DisableUserDto,
    auth: Authenticated = Depends(require_permission(Permission.USERS_MANAGE)),
    container: Container = Depends(get_container),
) -> UserDto:
    return unwrap(await container.user_service().disable(auth.actor, user_id, body.reason))


@router.post(USER_ENABLE_PATH, response_model=UserDto)
async def enable_user(
    user_id: uuid.UUID,
    auth: Authenticated = Depends(require_permission(Permission.USERS_MANAGE)),
    container: Container = Depends(get_container),
) -> UserDto:
    return unwrap(await container.user_service().enable(auth.actor, user_id))


@router.post(USER_RESET_LINK_PATH, response_model=ResetLinkDto)
async def issue_reset_link(
    user_id: uuid.UUID,
    auth: Authenticated = Depends(require_permission(Permission.USERS_MANAGE)),
    container: Container = Depends(get_container),
) -> ResetLinkDto:
    return unwrap(await container.user_service().issue_reset_link(auth.actor, user_id))
