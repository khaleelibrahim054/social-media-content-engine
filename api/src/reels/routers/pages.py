import uuid
from http import HTTPStatus

from fastapi import APIRouter, Depends, Request

from reels.auth.authenticated import Authenticated
from reels.auth.dependencies import require_permission
from reels.constants.permissions import Permission
from reels.constants.routes import (
    PAGE_ASSET_PATH,
    PAGE_ASSETS_PATH,
    PAGE_PATH,
    PAGE_SLOT_PATH,
    PAGE_SLOTS_PATH,
    PAGE_TEST_INSTAGRAM_PATH,
    PAGE_TEST_TELEGRAM_PATH,
    PAGES_PATH,
)
from reels.container import Container
from reels.dependencies import get_container
from reels.dtos.common import OkDto
from reels.dtos.page import AssetDto, PageDto, PageWriteDto, SlotDto, SlotWriteDto, TestResultDto
from reels.errors import ApiError, unwrap

router = APIRouter(tags=["pages"])


@router.get(
    PAGES_PATH,
    response_model=list[PageDto],
    dependencies=[Depends(require_permission(Permission.PAGES_VIEW))],
)
async def list_pages(container: Container = Depends(get_container)) -> list[PageDto]:
    return await container.page_service().list_pages()


@router.post(PAGES_PATH, response_model=PageDto, status_code=HTTPStatus.CREATED)
async def create_page(
    body: PageWriteDto,
    auth: Authenticated = Depends(require_permission(Permission.PAGES_MANAGE)),
    container: Container = Depends(get_container),
) -> PageDto:
    return unwrap(await container.page_service().create(auth.actor, body))


@router.get(
    PAGE_PATH, response_model=PageDto, dependencies=[Depends(require_permission(Permission.PAGES_VIEW))]
)
async def get_page(page_id: uuid.UUID, container: Container = Depends(get_container)) -> PageDto:
    page = await container.page_service().get(page_id)
    if page is None:
        raise ApiError(error_key="pages.not_found")
    return page


@router.put(PAGE_PATH, response_model=PageDto)
async def update_page(
    page_id: uuid.UUID,
    body: PageWriteDto,
    auth: Authenticated = Depends(require_permission(Permission.PAGES_MANAGE)),
    container: Container = Depends(get_container),
) -> PageDto:
    return unwrap(await container.page_service().update(auth.actor, page_id, body))


@router.delete(PAGE_PATH, response_model=OkDto)
async def delete_page(
    page_id: uuid.UUID,
    auth: Authenticated = Depends(require_permission(Permission.PAGES_MANAGE)),
    container: Container = Depends(get_container),
) -> OkDto:
    unwrap(await container.page_service().delete(auth.actor, page_id))
    return OkDto()


@router.get(
    PAGE_ASSETS_PATH,
    response_model=list[AssetDto],
    dependencies=[Depends(require_permission(Permission.PAGES_VIEW))],
)
async def list_assets(page_id: uuid.UUID, container: Container = Depends(get_container)) -> list[AssetDto]:
    return unwrap(await container.page_service().list_assets(page_id))


@router.put(PAGE_ASSET_PATH, response_model=AssetDto)
async def upload_asset(
    page_id: uuid.UUID,
    name: str,
    request: Request,
    auth: Authenticated = Depends(require_permission(Permission.PAGES_MANAGE)),
    container: Container = Depends(get_container),
) -> AssetDto:
    """The raw file is the request body; its type is the `Content-Type` header."""
    content_type = request.headers.get("content-type", "").split(";")[0].strip()
    return unwrap(
        await container.page_service().add_asset(
            auth.actor, page_id, name, content_type, await request.body()
        )
    )


@router.delete(PAGE_ASSET_PATH, response_model=OkDto)
async def delete_asset(
    page_id: uuid.UUID,
    name: str,
    auth: Authenticated = Depends(require_permission(Permission.PAGES_MANAGE)),
    container: Container = Depends(get_container),
) -> OkDto:
    unwrap(await container.page_service().delete_asset(auth.actor, page_id, name))
    return OkDto()


@router.get(
    PAGE_SLOTS_PATH,
    response_model=list[SlotDto],
    dependencies=[Depends(require_permission(Permission.PAGES_VIEW))],
)
async def list_slots(page_id: uuid.UUID, container: Container = Depends(get_container)) -> list[SlotDto]:
    return unwrap(await container.page_service().list_slots(page_id))


@router.post(PAGE_SLOTS_PATH, response_model=SlotDto, status_code=HTTPStatus.CREATED)
async def create_slot(
    page_id: uuid.UUID,
    body: SlotWriteDto,
    auth: Authenticated = Depends(require_permission(Permission.PAGES_MANAGE)),
    container: Container = Depends(get_container),
) -> SlotDto:
    return unwrap(await container.page_service().add_slot(auth.actor, page_id, body))


@router.put(PAGE_SLOT_PATH, response_model=SlotDto)
async def update_slot(
    page_id: uuid.UUID,
    slot_id: uuid.UUID,
    body: SlotWriteDto,
    auth: Authenticated = Depends(require_permission(Permission.PAGES_MANAGE)),
    container: Container = Depends(get_container),
) -> SlotDto:
    return unwrap(await container.page_service().update_slot(auth.actor, page_id, slot_id, body))


@router.delete(PAGE_SLOT_PATH, response_model=OkDto)
async def delete_slot(
    page_id: uuid.UUID,
    slot_id: uuid.UUID,
    auth: Authenticated = Depends(require_permission(Permission.PAGES_MANAGE)),
    container: Container = Depends(get_container),
) -> OkDto:
    unwrap(await container.page_service().delete_slot(auth.actor, page_id, slot_id))
    return OkDto()


@router.post(PAGE_TEST_INSTAGRAM_PATH, response_model=TestResultDto)
async def test_instagram(
    page_id: uuid.UUID,
    auth: Authenticated = Depends(require_permission(Permission.PAGES_MANAGE)),
    container: Container = Depends(get_container),
) -> TestResultDto:
    return unwrap(await container.page_service().test_instagram(auth.actor, page_id))


@router.post(PAGE_TEST_TELEGRAM_PATH, response_model=TestResultDto)
async def test_telegram(
    page_id: uuid.UUID,
    auth: Authenticated = Depends(require_permission(Permission.PAGES_MANAGE)),
    container: Container = Depends(get_container),
) -> TestResultDto:
    return unwrap(await container.page_service().test_telegram(auth.actor, page_id))
