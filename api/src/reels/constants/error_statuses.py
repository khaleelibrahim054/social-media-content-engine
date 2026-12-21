"""HTTP status for a service error key, chosen by the key's last segment. Anything else is 400."""

import http

ERROR_STATUS_BY_SUFFIX: dict[str, int] = {
    "not_found": http.HTTPStatus.NOT_FOUND,
    "forbidden": http.HTTPStatus.FORBIDDEN,
    "unauthenticated": http.HTTPStatus.UNAUTHORIZED,
    "invalid_credentials": http.HTTPStatus.UNAUTHORIZED,
    "locked": http.HTTPStatus.LOCKED,
    "rate_limited": http.HTTPStatus.TOO_MANY_REQUESTS,
    "exists": http.HTTPStatus.CONFLICT,
    "in_use": http.HTTPStatus.CONFLICT,
    "last_owner": http.HTTPStatus.CONFLICT,
    "csrf": http.HTTPStatus.FORBIDDEN,
    "account_disabled": http.HTTPStatus.FORBIDDEN,
    "system_locked": http.HTTPStatus.CONFLICT,
    "stale_version": http.HTTPStatus.CONFLICT,
    "illegal": http.HTTPStatus.CONFLICT,
    "not_approved": http.HTTPStatus.CONFLICT,
    "already_disabled": http.HTTPStatus.CONFLICT,
}
DEFAULT_ERROR_STATUS = http.HTTPStatus.BAD_REQUEST
