import uuid

from fastapi import APIRouter, Depends, Query

from reels.auth.authenticated import Authenticated
from reels.auth.dependencies import require_permission
from reels.constants.limits import PAGE_SIZE_DEFAULT, PAGE_SIZE_MAX
from reels.constants.permissions import Permission
from reels.constants.routes import JOB_RETRY_PATH, JOBS_PATH
from reels.container import Container
from reels.dependencies import get_container
from reels.dtos.job import JobDto, JobFilter, JobPageDto
from reels.enums.job_status import JobStatus
from reels.enums.job_type import JobType
from reels.errors import unwrap

router = APIRouter(tags=["jobs"])


@router.get(
    JOBS_PATH, response_model=JobPageDto, dependencies=[Depends(require_permission(Permission.REELS_VIEW))]
)
async def list_jobs(
    status: JobStatus | None = None,
    type: JobType | None = None,
    limit: int = Query(default=PAGE_SIZE_DEFAULT, ge=1, le=PAGE_SIZE_MAX),
    offset: int = Query(default=0, ge=0),
    container: Container = Depends(get_container),
) -> JobPageDto:
    return await container.job_service().list_jobs(
        JobFilter(status=status, type=type, limit=limit, offset=offset)
    )


@router.post(JOB_RETRY_PATH, response_model=JobDto)
async def retry_job(
    job_id: uuid.UUID,
    auth: Authenticated = Depends(require_permission(Permission.SETTINGS_MANAGE)),
    container: Container = Depends(get_container),
) -> JobDto:
    return unwrap(await container.job_service().retry(auth.actor, job_id))
