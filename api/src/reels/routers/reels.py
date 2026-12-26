import uuid
from datetime import datetime
from http import HTTPStatus

from fastapi import APIRouter, Depends, Query

from reels.auth.authenticated import Authenticated
from reels.auth.dependencies import require_permission
from reels.constants.limits import PAGE_SIZE_DEFAULT, PAGE_SIZE_MAX
from reels.constants.permissions import Permission
from reels.constants.routes import (
    CALENDAR_PATH,
    REEL_APPROVE_PATH,
    REEL_COMMENT_PATH,
    REEL_DROP_PATH,
    REEL_MEDIA_PATH,
    REEL_PATH,
    REEL_REGENERATE_PATH,
    REEL_RESCHEDULE_PATH,
    REEL_RETRY_PATH,
    REELS_PATH,
)
from reels.container import Container
from reels.dependencies import get_container
from reels.dtos.reel import (
    ApproveDto,
    CalendarItemDto,
    CommentDto,
    DropDto,
    MediaUrlsDto,
    ReelCreateDto,
    ReelDetailDto,
    ReelDto,
    ReelFilter,
    ReelListDto,
    RegenerateDto,
    RescheduleDto,
)
from reels.enums.reel_status import ReelStatus
from reels.errors import ApiError, unwrap

router = APIRouter(tags=["reels"])


@router.get(
    REELS_PATH, response_model=ReelListDto, dependencies=[Depends(require_permission(Permission.REELS_VIEW))]
)
async def list_reels(
    page_id: uuid.UUID | None = None,
    status: ReelStatus | None = None,
    date_from: datetime | None = Query(default=None, alias="from"),
    date_to: datetime | None = Query(default=None, alias="to"),
    descending: bool = False,
    limit: int = Query(default=PAGE_SIZE_DEFAULT, ge=1, le=PAGE_SIZE_MAX),
    offset: int = Query(default=0, ge=0),
    container: Container = Depends(get_container),
) -> ReelListDto:
    f = ReelFilter(
        page_id=page_id,
        status=status,
        date_from=date_from,
        date_to=date_to,
        descending=descending,
        limit=limit,
        offset=offset,
    )
    return await container.reel_service().list_reels(f)


@router.post(REELS_PATH, response_model=ReelDto, status_code=HTTPStatus.CREATED)
async def create_reel(
    body: ReelCreateDto,
    auth: Authenticated = Depends(require_permission(Permission.PLANS_MANAGE)),
    container: Container = Depends(get_container),
) -> ReelDto:
    return unwrap(await container.reel_service().create(auth.actor, body))


@router.get(
    REEL_PATH, response_model=ReelDetailDto, dependencies=[Depends(require_permission(Permission.REELS_VIEW))]
)
async def get_reel(reel_id: uuid.UUID, container: Container = Depends(get_container)) -> ReelDetailDto:
    detail = await container.reel_service().get_detail(reel_id)
    if detail is None:
        raise ApiError(error_key="reels.not_found")
    return detail


@router.post(REEL_APPROVE_PATH, response_model=ReelDto)
async def approve_reel(
    reel_id: uuid.UUID,
    body: ApproveDto,
    auth: Authenticated = Depends(require_permission(Permission.REELS_APPROVE)),
    container: Container = Depends(get_container),
) -> ReelDto:
    return unwrap(await container.reel_service().approve(auth.actor, reel_id, body.version))


@router.post(REEL_COMMENT_PATH, response_model=ReelDto)
async def comment_reel(
    reel_id: uuid.UUID,
    body: CommentDto,
    auth: Authenticated = Depends(require_permission(Permission.REELS_COMMENT)),
    container: Container = Depends(get_container),
) -> ReelDto:
    return unwrap(await container.reel_service().comment(auth.actor, reel_id, body.version, body.comment))


@router.post(REEL_RESCHEDULE_PATH, response_model=ReelDto)
async def reschedule_reel(
    reel_id: uuid.UUID,
    body: RescheduleDto,
    auth: Authenticated = Depends(require_permission(Permission.REELS_RESCHEDULE)),
    container: Container = Depends(get_container),
) -> ReelDto:
    return unwrap(
        await container.reel_service().reschedule(auth.actor, reel_id, body.scheduled_at, body.next_free_slot)
    )


@router.post(REEL_DROP_PATH, response_model=ReelDto)
async def drop_reel(
    reel_id: uuid.UUID,
    body: DropDto,
    auth: Authenticated = Depends(require_permission(Permission.REELS_DROP)),
    container: Container = Depends(get_container),
) -> ReelDto:
    return unwrap(await container.reel_service().drop(auth.actor, reel_id, body.reason))


@router.post(REEL_RETRY_PATH, response_model=ReelDto)
async def retry_reel(
    reel_id: uuid.UUID,
    auth: Authenticated = Depends(require_permission()),
    container: Container = Depends(get_container),
) -> ReelDto:
    """The service checks the permission that fits the failed step (regenerate or publish retry)."""
    return unwrap(await container.reel_service().retry(auth.actor, reel_id))


@router.post(REEL_REGENERATE_PATH, response_model=ReelDto)
async def regenerate_reel(
    reel_id: uuid.UUID,
    body: RegenerateDto,
    auth: Authenticated = Depends(require_permission(Permission.REELS_REGENERATE)),
    container: Container = Depends(get_container),
) -> ReelDto:
    return unwrap(await container.reel_service().regenerate(auth.actor, reel_id, body.reason))


@router.get(
    REEL_MEDIA_PATH,
    response_model=MediaUrlsDto,
    dependencies=[Depends(require_permission(Permission.REELS_VIEW))],
)
async def reel_media(
    reel_id: uuid.UUID, version: int, container: Container = Depends(get_container)
) -> MediaUrlsDto:
    return unwrap(await container.reel_service().media_urls(reel_id, version))


@router.get(
    CALENDAR_PATH,
    response_model=list[CalendarItemDto],
    dependencies=[Depends(require_permission(Permission.REELS_VIEW))],
)
async def calendar(
    date_from: datetime = Query(alias="from"),
    date_to: datetime = Query(alias="to"),
    page_id: uuid.UUID | None = Query(default=None, alias="page"),
    container: Container = Depends(get_container),
) -> list[CalendarItemDto]:
    return await container.reel_service().calendar(date_from, date_to, page_id)
