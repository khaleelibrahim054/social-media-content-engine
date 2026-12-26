import http

from fastapi import APIRouter, Depends, Header, Response

from reels.auth.public import public_route
from reels.constants.limits import MEDIA_CACHE_MAX_AGE_SEC
from reels.constants.routes import MEDIA_PATH
from reels.container import Container
from reels.dependencies import get_container
from reels.domain.http_range import parse_range
from reels.errors import unwrap

router = APIRouter(tags=["media"])


@router.get(MEDIA_PATH, dependencies=[Depends(public_route)])
async def media(
    token: str,
    range_header: str | None = Header(default=None, alias="Range"),
    container: Container = Depends(get_container),
) -> Response:
    """A signed link is the credential (it expires); Instagram and the browser fetch videos through it."""
    file = unwrap(await container.media_service().fetch(token))
    size = len(file.data)
    headers = {"Accept-Ranges": "bytes", "Cache-Control": f"private, max-age={MEDIA_CACHE_MAX_AGE_SEC}"}
    try:
        span = parse_range(range_header, size)
    except ValueError:
        return Response(
            status_code=http.HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE,
            headers={**headers, "Content-Range": f"bytes */{size}"},
        )
    if span is None:
        return Response(
            file.data, status_code=http.HTTPStatus.OK, media_type=file.content_type, headers=headers
        )
    start, end = span
    headers["Content-Range"] = f"bytes {start}-{end}/{size}"
    return Response(
        file.data[start : end + 1],
        status_code=http.HTTPStatus.PARTIAL_CONTENT,
        media_type=file.content_type,
        headers=headers,
    )
