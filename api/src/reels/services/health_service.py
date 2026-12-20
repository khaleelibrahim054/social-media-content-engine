from reels.dtos.health import HealthDto
from reels.enums.health_status import HealthStatus
from reels.repositories.health_repository import HealthRepository


class HealthService:
    def __init__(self, repository: HealthRepository) -> None:
        self._repository = repository

    async def check(self) -> HealthDto:
        if await self._repository.database_ok():
            return HealthDto(status=HealthStatus.OK)
        return HealthDto(status=HealthStatus.ERROR)
