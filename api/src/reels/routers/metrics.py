import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, Query

from reels.auth.dependencies import require_permission
from reels.constants.limits import PAGE_SIZE_DEFAULT, PAGE_SIZE_MAX
from reels.constants.permissions import Permission
from reels.constants.routes import METRICS_OVERVIEW_PATH, METRICS_REELS_PATH
from reels.container import Container
from reels.dependencies import get_container
from reels.dtos.metrics import MetricsOverviewDto, ReelMetricsPageDto
from reels.errors import unwrap

router = APIRouter(tags=["metrics"])


@router.get(
    METRICS_OVERVIEW_PATH,
    response_model=MetricsOverviewDto,
    dependencies=[Depends(require_permission(Permission.METRICS_VIEW))],
)
async def overview(
    page_id: uuid.UUID | None = Query(default=None, alias="page"),
    date_from: datetime | None = Query(default=None, alias="from"),
    date_to: datetime | None = Query(default=None, alias="to"),
    container: Container = Depends(get_container),
) -> MetricsOverviewDto:
    return unwrap(await container.metrics_service().overview(page_id, date_from, date_to))


@router.get(
    METRICS_REELS_PATH,
    response_model=ReelMetricsPageDto,
    dependencies=[Depends(require_permission(Permission.METRICS_VIEW))],
)
async def reel_metrics(
    page_id: uuid.UUID | None = Query(default=None, alias="page"),
    date_from: datetime | None = Query(default=None, alias="from"),
    date_to: datetime | None = Query(default=None, alias="to"),
    limit: int = Query(default=PAGE_SIZE_DEFAULT, ge=1, le=PAGE_SIZE_MAX),
    offset: int = Query(default=0, ge=0),
    container: Container = Depends(get_container),
) -> ReelMetricsPageDto:
    return unwrap(await container.metrics_service().reels(page_id, date_from, date_to, limit, offset))
