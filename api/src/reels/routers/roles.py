import uuid
from http import HTTPStatus

from fastapi import APIRouter, Depends

from reels.auth.authenticated import Authenticated
from reels.auth.dependencies import require_permission
from reels.constants.permissions import Permission
from reels.constants.routes import PERMISSIONS_PATH, ROLE_PATH, ROLES_PATH
from reels.container import Container
from reels.dependencies import get_container
from reels.dtos.common import OkDto
from reels.dtos.role import PermissionDto, RoleDto, RoleWriteDto
from reels.errors import ApiError, unwrap

router = APIRouter(tags=["roles"])


@router.get(
    ROLES_PATH,
    response_model=list[RoleDto],
    dependencies=[Depends(require_permission(Permission.ROLES_MANAGE))],
)
async def list_roles(container: Container = Depends(get_container)) -> list[RoleDto]:
    return await container.role_service().list_roles()


@router.post(ROLES_PATH, response_model=RoleDto, status_code=HTTPStatus.CREATED)
async def create_role(
    body: RoleWriteDto,
    auth: Authenticated = Depends(require_permission(Permission.ROLES_MANAGE)),
    container: Container = Depends(get_container),
) -> RoleDto:
    return unwrap(await container.role_service().create(auth.actor, body))


@router.get(
    ROLE_PATH, response_model=RoleDto, dependencies=[Depends(require_permission(Permission.ROLES_MANAGE))]
)
async def get_role(role_id: uuid.UUID, container: Container = Depends(get_container)) -> RoleDto:
    role = await container.role_service().get_role(role_id)
    if role is None:
        raise ApiError(error_key="roles.not_found")
    return role


@router.patch(ROLE_PATH, response_model=RoleDto)
async def update_role(
    role_id: uuid.UUID,
    body: RoleWriteDto,
    auth: Authenticated = Depends(require_permission(Permission.ROLES_MANAGE)),
    container: Container = Depends(get_container),
) -> RoleDto:
    return unwrap(await container.role_service().update(auth.actor, role_id, body))


@router.delete(ROLE_PATH, response_model=OkDto)
async def delete_role(
    role_id: uuid.UUID,
    auth: Authenticated = Depends(require_permission(Permission.ROLES_MANAGE)),
    container: Container = Depends(get_container),
) -> OkDto:
    unwrap(await container.role_service().delete(auth.actor, role_id))
    return OkDto()


@router.get(
    PERMISSIONS_PATH,
    response_model=list[PermissionDto],
    dependencies=[Depends(require_permission(Permission.ROLES_MANAGE))],
)
async def permission_catalogue(container: Container = Depends(get_container)) -> list[PermissionDto]:
    return container.role_service().catalogue()
