from fastapi import APIRouter, Depends

from reels.auth.authenticated import Authenticated
from reels.auth.dependencies import require_permission
from reels.constants.permissions import Permission
from reels.constants.routes import HEALTH_INTEGRATIONS_PATH, SETTINGS_PATH
from reels.container import Container
from reels.dependencies import get_container
from reels.dtos.health import IntegrationHealthDto
from reels.dtos.runtime_settings import RuntimeSettingsDto, RuntimeSettingsUpdateDto
from reels.errors import unwrap

router = APIRouter(tags=["settings"])


@router.get(
    SETTINGS_PATH,
    response_model=RuntimeSettingsDto,
    dependencies=[Depends(require_permission(Permission.SETTINGS_MANAGE))],
)
async def get_settings(container: Container = Depends(get_container)) -> RuntimeSettingsDto:
    return await container.settings_service().get()


@router.patch(SETTINGS_PATH, response_model=RuntimeSettingsDto)
async def update_settings(
    body: RuntimeSettingsUpdateDto,
    auth: Authenticated = Depends(require_permission(Permission.SETTINGS_MANAGE)),
    container: Container = Depends(get_container),
) -> RuntimeSettingsDto:
    return unwrap(await container.settings_service().update(auth.actor, body))


@router.get(
    HEALTH_INTEGRATIONS_PATH,
    response_model=list[IntegrationHealthDto],
    dependencies=[Depends(require_permission(Permission.SETTINGS_MANAGE))],
)
async def integration_health(container: Container = Depends(get_container)) -> list[IntegrationHealthDto]:
    return [IntegrationHealthDto(name=n, mode=m) for n, m in container.integration_modes().items()]
