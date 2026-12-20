import hmac
from collections.abc import Awaitable, Callable

from fastapi import Depends, Request

from reels.auth.actor import Actor
from reels.auth.authenticated import Authenticated
from reels.constants.audit_actions import AuditAction
from reels.constants.permissions import Permission
from reels.constants.routes import CSRF_HEADER_NAME, SESSION_COOKIE_NAME
from reels.container import Container
from reels.dependencies import get_container
from reels.errors import ApiError

SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})


def require_permission(*permissions: Permission) -> Callable[..., Awaitable[Authenticated]]:
    """Route dependency: a valid session, a matching CSRF token on state-changing requests, and every listed
    permission. With no permissions it only requires a signed-in user."""

    async def dependency(request: Request, container: Container = Depends(get_container)) -> Authenticated:
        ip = request.client.host if request.client else None
        token = request.cookies.get(SESSION_COOKIE_NAME)
        auth = await container.auth_service().authenticate(token, ip) if token else None
        if auth is None:
            raise ApiError(error_key="auth.unauthenticated")
        if request.method not in SAFE_METHODS:
            sent = request.headers.get(CSRF_HEADER_NAME, "")
            if not hmac.compare_digest(sent.encode(), auth.session.csrf_token.encode()):
                await _refuse(container, auth.actor, AuditAction.AUTH_CSRF_REJECTED, request)
                raise ApiError(error_key="auth.csrf")
        missing = [p for p in permissions if not auth.actor.can(p)]
        if missing:
            await _refuse(container, auth.actor, AuditAction.AUTH_PERMISSION_DENIED, request, missing)
            raise ApiError(error_key="auth.forbidden")
        return auth

    return dependency


async def _refuse(
    container: Container,
    actor: Actor,
    action: AuditAction,
    request: Request,
    missing: list[Permission] | None = None,
) -> None:
    data = {"method": request.method, "path": request.url.path}
    if missing:
        data["missing"] = ",".join(p.value for p in missing)
    await container.auth_service().record_refusal(actor, action, data)
