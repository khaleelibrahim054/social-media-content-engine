from reels.dtos.job import JobDto
from reels.services.storage_cleanup_service import StorageCleanupService


class CleanupStorageHandler:
    def __init__(self, service: StorageCleanupService) -> None:
        self._service = service

    async def handle(self, job: JobDto) -> None:
        await self._service.run()
