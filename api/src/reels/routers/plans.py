import uuid
from http import HTTPStatus

from fastapi import APIRouter, Depends

from reels.auth.authenticated import Authenticated
from reels.auth.dependencies import require_permission
from reels.constants.permissions import Permission
from reels.constants.routes import PAGE_PLAN_GENERATE_PATH, PAGE_PLAN_PATH, PLAN_ITEM_PATH
from reels.container import Container
from reels.dependencies import get_container
from reels.dtos.common import OkDto
from reels.dtos.plan import PlanItemDto, PlanItemWriteDto
from reels.errors import unwrap

router = APIRouter(tags=["plans"])


@router.get(
    PAGE_PLAN_PATH,
    response_model=list[PlanItemDto],
    dependencies=[Depends(require_permission(Permission.PAGES_VIEW))],
)
async def list_plan_items(
    page_id: uuid.UUID, container: Container = Depends(get_container)
) -> list[PlanItemDto]:
    return unwrap(await container.plan_service().list_items(page_id))


@router.post(PAGE_PLAN_PATH, response_model=PlanItemDto, status_code=HTTPStatus.CREATED)
async def create_plan_item(
    page_id: uuid.UUID,
    body: PlanItemWriteDto,
    auth: Authenticated = Depends(require_permission(Permission.PLANS_MANAGE)),
    container: Container = Depends(get_container),
) -> PlanItemDto:
    return unwrap(await container.plan_service().create(auth.actor, page_id, body))


@router.put(PLAN_ITEM_PATH, response_model=PlanItemDto)
async def update_plan_item(
    item_id: uuid.UUID,
    body: PlanItemWriteDto,
    auth: Authenticated = Depends(require_permission(Permission.PLANS_MANAGE)),
    container: Container = Depends(get_container),
) -> PlanItemDto:
    return unwrap(await container.plan_service().update(auth.actor, item_id, body))


@router.delete(PLAN_ITEM_PATH, response_model=OkDto)
async def delete_plan_item(
    item_id: uuid.UUID,
    auth: Authenticated = Depends(require_permission(Permission.PLANS_MANAGE)),
    container: Container = Depends(get_container),
) -> OkDto:
    unwrap(await container.plan_service().delete(auth.actor, item_id))
    return OkDto()


@router.post(PAGE_PLAN_GENERATE_PATH, response_model=OkDto, status_code=HTTPStatus.ACCEPTED)
async def generate_plan(
    page_id: uuid.UUID,
    auth: Authenticated = Depends(require_permission(Permission.PLANS_MANAGE)),
    container: Container = Depends(get_container),
) -> OkDto:
    unwrap(await container.plan_service().generate(auth.actor, page_id))
    return OkDto()
