import httpx

from reels.constants.audit_actions import AuditAction
from reels.constants.routes import API_PREFIX, CSRF_HEADER_NAME, SESSION_COOKIE_NAME
from reels.container import Container
from reels.dtos.audit import AuditFilter
from reels.enums.role_key import RoleKey
from tests.support.factories import OWNER_EMAIL, PASSWORD, full_actor, make_user

P = API_PREFIX


async def _sign_in(client: httpx.AsyncClient, email: str = OWNER_EMAIL, password: str = PASSWORD) -> dict:  # type: ignore[type-arg]
    response = await client.post(f"{P}/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    data: dict = response.json()  # type: ignore[type-arg]
    return data


async def _count(container: Container, action: AuditAction) -> int:
    return (await container.audit_service().search(AuditFilter(action=action.value))).total


async def test_login_sets_a_secure_httponly_samesite_strict_cookie(
    client: httpx.AsyncClient, container: Container
) -> None:
    await make_user(container)
    response = await client.post(f"{P}/auth/login", json={"email": OWNER_EMAIL, "password": PASSWORD})
    cookie = response.headers["set-cookie"].lower()
    assert SESSION_COOKIE_NAME in cookie
    assert "httponly" in cookie and "secure" in cookie and "samesite=strict" in cookie
    body = response.json()
    assert body["csrfToken"] and body["user"]["email"] == OWNER_EMAIL
    assert "passwordHash" not in response.text and "password_hash" not in response.text


async def test_wrong_credentials_return_the_error_shape_with_a_message_not_a_key(
    client: httpx.AsyncClient, container: Container
) -> None:
    await make_user(container)
    response = await client.post(f"{P}/auth/login", json={"email": OWNER_EMAIL, "password": "nope nope nope"})
    assert response.status_code == 401
    assert response.json() == {"errorKey": "auth.invalid_credentials", "message": "Wrong e-mail or password."}


async def test_me_needs_a_session_and_returns_permissions_and_csrf(
    client: httpx.AsyncClient, container: Container
) -> None:
    await make_user(container)
    assert (await client.get(f"{P}/me")).status_code == 401
    login = await _sign_in(client)
    me = (await client.get(f"{P}/me")).json()
    assert me["csrfToken"] == login["csrfToken"] and "users:manage" in me["permissions"]


async def test_state_changing_requests_require_the_csrf_header(
    client: httpx.AsyncClient, container: Container
) -> None:
    await make_user(container)
    login = await _sign_in(client)
    refused = await client.post(f"{P}/auth/logout")
    assert refused.status_code == 403 and refused.json()["errorKey"] == "auth.csrf"
    wrong = await client.post(f"{P}/auth/logout", headers={CSRF_HEADER_NAME: "wrong"})
    assert wrong.status_code == 403
    assert await _count(container, AuditAction.AUTH_CSRF_REJECTED) == 2
    assert (await client.get(f"{P}/me")).status_code == 200  # still signed in
    ok = await client.post(f"{P}/auth/logout", headers={CSRF_HEADER_NAME: login["csrfToken"]})
    assert ok.status_code == 200
    assert (await client.get(f"{P}/me")).status_code == 401


async def test_every_write_route_checks_csrf(client: httpx.AsyncClient, container: Container) -> None:
    owner = await make_user(container)
    await _sign_in(client)
    for method, path in (
        ("post", "/users"),
        ("patch", f"/users/{owner.id}"),
        ("post", "/roles"),
        ("delete", f"/roles/{owner.id}"),
    ):
        response = await client.request(method, f"{P}{path}", json={})
        assert response.status_code == 403 and response.json()["errorKey"] == "auth.csrf", (method, path)


async def test_missing_permission_is_refused_and_audited(
    client: httpx.AsyncClient, container: Container
) -> None:
    await make_user(container, "rev@example.test", role=RoleKey.REVIEWER)
    await _sign_in(client, "rev@example.test")
    for path in ("/users", "/roles", "/permissions", "/audit", "/audit/export"):
        response = await client.get(f"{P}{path}")
        assert response.status_code == 403, path
        assert response.json()["errorKey"] == "auth.forbidden"
    assert await _count(container, AuditAction.AUTH_PERMISSION_DENIED) == 5


async def test_user_role_and_permission_endpoints(client: httpx.AsyncClient, container: Container) -> None:
    await make_user(container)
    csrf = {CSRF_HEADER_NAME: (await _sign_in(client))["csrfToken"]}
    catalogue = (await client.get(f"{P}/permissions")).json()
    assert len(catalogue) == 15 and {"key", "labelKey"} == set(catalogue[0])

    role = await client.post(
        f"{P}/roles", json={"name": "Helpers", "permissions": ["reels:view"]}, headers=csrf
    )
    assert role.status_code == 201
    dup = await client.post(f"{P}/roles", json={"name": "helpers"}, headers=csrf)
    assert dup.status_code == 409 and dup.json()["errorKey"] == "roles.name_exists"

    invited = await client.post(
        f"{P}/users",
        json={"email": "h@example.test", "name": "H", "roleIds": [role.json()["id"]]},
        headers=csrf,
    )
    assert invited.status_code == 201 and invited.json()["token"]
    user_id = invited.json()["user"]["id"]
    assert (await client.get(f"{P}/users/{user_id}")).json()["roles"][0]["name"] == "Helpers"
    assert len((await client.get(f"{P}/users")).json()) == 2
    disabled = await client.post(
        f"{P}/users/{user_id}/disable", json={"reason": "left the team"}, headers=csrf
    )
    assert disabled.json()["status"] == "Disabled"
    assert (await client.get(f"{P}/users/{user_id}/nope")).status_code == 404
    missing = await client.get(f"{P}/users/00000000-0000-7000-8000-000000000000")
    assert missing.status_code == 404 and missing.json()["errorKey"] == "users.not_found"


async def test_reset_flow_over_http(client: httpx.AsyncClient, container: Container) -> None:
    owner = await make_user(container)
    other = await make_user(container, "rev@example.test", role=RoleKey.REVIEWER)
    request = await client.post(f"{P}/auth/password/reset-request", json={"email": "rev@example.test"})
    assert request.status_code == 200 and request.json() == {"ok": True}
    assert (
        await client.post(f"{P}/auth/password/reset-request", json={"email": "ghost@example.test"})
    ).json() == {"ok": True}
    link = await container.user_service().issue_reset_link(full_actor(owner), other.id)
    token = link.value.token  # type: ignore[union-attr]
    done = await client.post(
        f"{P}/auth/password/reset", json={"token": token, "password": "a brand new password"}
    )
    assert done.status_code == 200
    again = await client.post(
        f"{P}/auth/password/reset", json={"token": token, "password": "yet another password"}
    )
    assert again.status_code == 400 and again.json()["errorKey"] == "auth.reset_token_invalid"


async def test_audit_endpoint_and_csv_export(client: httpx.AsyncClient, container: Container) -> None:
    await make_user(container)
    await _sign_in(client)
    page = (await client.get(f"{P}/audit", params={"action": "auth.sign_in"})).json()
    assert page["total"] == 1 and page["items"][0]["actorName"]
    export = await client.get(f"{P}/audit/export")
    assert export.status_code == 200
    assert export.headers["content-type"].startswith("text/csv")
    assert export.content.startswith(b"\xef\xbb\xbf") and b"auth.sign_in" in export.content


async def test_health_stays_public(client: httpx.AsyncClient) -> None:
    assert (await client.get(f"{P}/health")).status_code == 200


async def test_telegram_link_code_is_issued_to_the_signed_in_user_and_works_once(
    client: httpx.AsyncClient, container: Container
) -> None:
    user = await make_user(container)
    body = await _sign_in(client)
    assert (await client.post(f"{P}/me/telegram-link")).status_code == 403  # CSRF header missing
    response = await client.post(f"{P}/me/telegram-link", headers={CSRF_HEADER_NAME: body["csrfToken"]})
    assert response.status_code == 201
    code = response.json()["code"]
    assert response.json()["expiresAt"]
    linked = await container.telegram_link_service().link(code, 555, 1)
    assert linked.value.id == user.id  # type: ignore[union-attr]
    assert await _count(container, AuditAction.TELEGRAM_LINK_CODE_ISSUED) == 1


async def test_telegram_link_code_needs_a_session(client: httpx.AsyncClient) -> None:
    assert (await client.post(f"{P}/me/telegram-link")).status_code == 401
