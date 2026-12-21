from typing import Protocol

from reels.dtos.job import JobDto


class JobHandler(Protocol):
    """Runs one job. Returns when done; raises `JobPermanentError` for a final failure, any other exception
    to be retried with backoff."""

    async def handle(self, job: JobDto) -> None: ...
