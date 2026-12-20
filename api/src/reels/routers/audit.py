from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response

from reels.auth.authenticated import Authenticated
from reels.auth.dependencies import require_permission
from reels.constants.permissions import Permission
from reels.constants.routes import AUDIT_EXPORT_PATH, AUDIT_PATH
from reels.container import Container
from reels.dependencies import get_container
from reels.dtos.audit import AuditFilter, AuditPageDto
from reels.errors import unwrap

router = APIRouter(tags=["audit"])


@router.get(
    AUDIT_PATH, response_model=AuditPageDto, dependencies=[Depends(require_permission(Permission.AUDIT_VIEW))]
)
async def search_audit(
    filters: Annotated[AuditFilter, Query()], container: Container = Depends(get_container)
) -> AuditPageDto:
    return await container.audit_service().search(filters)


@router.get(AUDIT_EXPORT_PATH)
async def export_audit(
    filters: Annotated[AuditFilter, Query()],
    auth: Authenticated = Depends(require_permission(Permission.AUDIT_VIEW)),
    container: Container = Depends(get_container),
) -> Response:
    content = unwrap(await container.audit_service().export_csv(auth.actor, filters))
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="audit-log.csv"'},
    )
