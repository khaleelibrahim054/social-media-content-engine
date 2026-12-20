from fastapi import APIRouter, Depends, Response, status

from reels.auth.public import public_route
from reels.constants.routes import HEALTH_PATH
from reels.container import Container
from reels.dependencies import get_container
from reels.dtos.health import HealthDto
from reels.enums.health_status import HealthStatus

router = APIRouter(tags=["health"])


@router.get(HEALTH_PATH, response_model=HealthDto, dependencies=[Depends(public_route)])
async def health(response: Response, container: Container = Depends(get_container)) -> HealthDto:
    result = await container.health_service().check()
    if result.status is not HealthStatus.OK:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return result
