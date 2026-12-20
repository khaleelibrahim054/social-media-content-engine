from reels.auth.tokens import hash_token
from reels.constants.audit_actions import AuditAction
from reels.constants.permissions import Permission
from reels.container import Container
from reels.dtos.audit import AuditFilter
from reels.dtos.role import RoleWriteDto
from reels.enums.role_key import RoleKey
from reels.enums.user_status import UserStatus
from reels.result import Err, Ok, Result
from reels.services.auth_service import LoginResult
from tests.support.factories import OWNER_EMAIL, PASSWORD, actor_with, full_actor, make_user
from tests.support.fixed_clock import FixedClock


async def _login(
    container: Container, email: str = OWNER_EMAIL, password: str = PASSWORD, ip: str = "10.0.0.1"
) -> Result[LoginResult]:
    return await container.auth_service().login(email, password, ip, "pytest")


async def _actions(container: Container) -> list[str]:
    page = await container.audit_service().search(AuditFilter())
    return [e.action for e in page.items]


async def test_login_ok_creates_a_session_and_audits(container: Container) -> None:
    user = await make_user(container)
    result = await _login(container)
    assert isinstance(result, Ok)
    assert result.value.me.user.id == user.id
    assert result.value.me.csrf_token
    assert AuditAction.AUTH_SIGN_IN in await _actions(container)
    auth = await container.auth_service().authenticate(result.value.session_token, "10.0.0.1")
    assert auth is not None and auth.actor.user_id == user.id


async def test_the_session_token_is_stored_only_as_a_sha256_hash(container: Container) -> None:
    await make_user(container)
    result = await _login(container)
    assert isinstance(result, Ok)
    async with container.unit_of_work() as uow:
        stored = await uow.sessions.get_live(hash_token(result.value.session_token))
        assert stored is not None
        assert await uow.sessions.get_live(result.value.session_token) is None


async def test_login_is_case_insensitive_on_email(container: Container) -> None:
    await make_user(container)
    assert isinstance(await _login(container, email=OWNER_EMAIL.upper()), Ok)


async def test_wrong_password_and_unknown_email_give_the_same_error(container: Container) -> None:
    await make_user(container)
    wrong = await _login(container, password="not the password")
    unknown = await _login(container, email="nobody@example.test")
    assert wrong == unknown == Err("auth.invalid_credentials")
    assert (await _actions(container)).count(AuditAction.AUTH_SIGN_IN_FAILED) == 2


async def test_account_locks_after_repeated_failures_and_unlocks_later(
    container: Container, clock: FixedClock
) -> None:
    await make_user(container)
    for _ in range(container.settings.max_failed_logins):
        assert await _login(container, password="bad password") == Err("auth.invalid_credentials")
    assert AuditAction.AUTH_LOCKED in await _actions(container)
    assert await _login(container) == Err("auth.locked")  # even the right password is refused
    clock.advance(minutes=container.settings.lockout_minutes + 1)
    assert isinstance(await _login(container), Ok)


async def test_a_successful_login_resets_the_failure_count(container: Container) -> None:
    await make_user(container)
    for _ in range(container.settings.max_failed_logins - 1):
        await _login(container, password="bad password")
    assert isinstance(await _login(container), Ok)
    for _ in range(container.settings.max_failed_logins - 1):
        assert await _login(container, password="bad password") == Err("auth.invalid_credentials")
    assert isinstance(await _login(container), Ok)


async def test_disabled_and_invited_users_cannot_sign_in(container: Container) -> None:
    await make_user(container, "off@example.test", status=UserStatus.DISABLED)
    await make_user(container, "new@example.test", status=UserStatus.INVITED, password=None)
    assert await _login(container, "off@example.test") == Err("auth.account_disabled")
    assert await _login(container, "new@example.test") == Err("auth.invalid_credentials")


async def test_login_is_rate_limited_per_client(container: Container, clock: FixedClock) -> None:
    await make_user(container)
    limit = container.settings.login_rate_limit_attempts
    for _ in range(limit):
        await _login(container, email="nobody@example.test", ip="9.9.9.9")
    assert await _login(container, ip="9.9.9.9") == Err("auth.rate_limited")
    assert isinstance(await _login(container, ip="8.8.8.8"), Ok)  # another client is unaffected
    clock.advance(seconds=container.settings.login_rate_limit_window_sec + 1)
    assert isinstance(await _login(container, ip="9.9.9.9"), Ok)


async def test_disabling_a_user_revokes_their_sessions_at_the_next_request(container: Container) -> None:
    admin = await make_user(container, "admin@example.test")
    victim = await make_user(container, "victim@example.test", role=RoleKey.REVIEWER)
    login = await _login(container, "victim@example.test")
    assert isinstance(login, Ok)
    token = login.value.session_token
    assert await container.auth_service().authenticate(token, None) is not None

    assert isinstance(await container.user_service().disable(full_actor(admin), victim.id, "left"), Ok)

    assert await container.auth_service().authenticate(token, None) is None


async def test_changing_a_roles_permissions_applies_to_live_sessions(container: Container) -> None:
    admin = await make_user(container, "admin@example.test")
    await make_user(container, "rev@example.test", role=RoleKey.REVIEWER)
    login = await _login(container, "rev@example.test")
    assert isinstance(login, Ok)
    token = login.value.session_token
    before = await container.auth_service().authenticate(token, None)
    assert before is not None and before.actor.can(Permission.REELS_APPROVE)

    roles = await container.role_service().list_roles()
    reviewer_role = next(r for r in roles if r.system_key is RoleKey.REVIEWER)
    keep = [p for p in reviewer_role.permissions if p != Permission.REELS_APPROVE.value]
    update = await container.role_service().update(
        full_actor(admin), reviewer_role.id, RoleWriteDto(name=reviewer_role.name, permissions=keep)
    )
    assert isinstance(update, Ok)

    after = await container.auth_service().authenticate(token, None)
    assert after is not None and not after.actor.can(Permission.REELS_APPROVE)
    assert after.actor.can(Permission.REELS_VIEW)


async def test_logout_revokes_the_session(container: Container) -> None:
    await make_user(container)
    login = await _login(container)
    assert isinstance(login, Ok)
    auth = await container.auth_service().authenticate(login.value.session_token, None)
    assert auth is not None
    await container.auth_service().logout(auth)
    assert await container.auth_service().authenticate(login.value.session_token, None) is None
    assert AuditAction.AUTH_SIGN_OUT in await _actions(container)


async def test_sessions_expire(container: Container, clock: FixedClock) -> None:
    await make_user(container)
    login = await _login(container)
    assert isinstance(login, Ok)
    clock.advance(hours=container.settings.session_ttl_hours, seconds=1)
    assert await container.auth_service().authenticate(login.value.session_token, None) is None


async def test_reset_token_is_single_use_and_revokes_sessions(container: Container) -> None:
    admin = await make_user(container, "admin@example.test")
    user = await make_user(container, "rev@example.test", role=RoleKey.REVIEWER)
    old = await _login(container, "rev@example.test")
    assert isinstance(old, Ok)
    issued = await container.user_service().issue_reset_link(full_actor(admin), user.id)
    assert isinstance(issued, Ok)
    token = issued.value.token

    first = await container.auth_service().reset_password(token, "a brand new password", None)
    second = await container.auth_service().reset_password(token, "another new password", None)

    assert isinstance(first, Ok)
    assert second == Err("auth.reset_token_invalid")
    assert isinstance(await _login(container, "rev@example.test", "a brand new password"), Ok)
    assert await _login(container, "rev@example.test") == Err("auth.invalid_credentials")
    assert await container.auth_service().authenticate(old.value.session_token, None) is None


async def test_reset_token_expires(container: Container, clock: FixedClock) -> None:
    admin = await make_user(container, "admin@example.test")
    user = await make_user(container, "rev@example.test", role=RoleKey.REVIEWER)
    issued = await container.user_service().issue_reset_link(full_actor(admin), user.id)
    assert isinstance(issued, Ok)
    clock.advance(minutes=container.settings.reset_token_ttl_minutes, seconds=1)
    result = await container.auth_service().reset_password(issued.value.token, "a brand new password", None)
    assert result == Err("auth.reset_token_invalid")


async def test_reset_tokens_are_stored_hashed_and_unknown_tokens_fail(container: Container) -> None:
    admin = await make_user(container, "admin@example.test")
    user = await make_user(container, "rev@example.test", role=RoleKey.REVIEWER)
    issued = await container.user_service().issue_reset_link(full_actor(admin), user.id)
    assert isinstance(issued, Ok)
    async with container.unit_of_work() as uow:
        assert await uow.reset_tokens.get_by_hash(hash_token(issued.value.token)) is not None
        assert await uow.reset_tokens.get_by_hash(issued.value.token) is None
    assert await container.auth_service().reset_password("nope", "a brand new password", None) == Err(
        "auth.reset_token_invalid"
    )


async def test_reset_rejects_a_short_password_without_consuming_the_token(container: Container) -> None:
    admin = await make_user(container, "admin@example.test")
    user = await make_user(container, "rev@example.test", role=RoleKey.REVIEWER)
    issued = await container.user_service().issue_reset_link(full_actor(admin), user.id)
    assert isinstance(issued, Ok)
    assert await container.auth_service().reset_password(issued.value.token, "short", None) == Err(
        "auth.password_too_short"
    )
    done = await container.auth_service().reset_password(issued.value.token, "long enough password", None)
    assert isinstance(done, Ok)


async def test_reset_request_always_succeeds_and_is_audited(container: Container) -> None:
    await make_user(container)
    await container.auth_service().request_reset(OWNER_EMAIL, "1.1.1.1")
    await container.auth_service().request_reset("nobody@example.test", "1.1.1.1")
    actions = await _actions(container)
    assert actions.count(AuditAction.AUTH_PASSWORD_RESET_REQUESTED) == 2


async def test_an_invited_user_activates_by_setting_a_password(container: Container) -> None:
    admin = await make_user(container, "admin@example.test")
    from reels.dtos.user import UserCreateDto

    created = await container.user_service().create(
        full_actor(admin), UserCreateDto(email="New@Example.test", name="New Person")
    )
    assert isinstance(created, Ok)
    assert created.value.user.status is UserStatus.INVITED
    assert await _login(container, "new@example.test") == Err("auth.invalid_credentials")
    assert isinstance(
        await container.auth_service().reset_password(created.value.token, "my first password", None), Ok
    )
    assert isinstance(await _login(container, "new@example.test", "my first password"), Ok)


async def test_services_refuse_writes_without_the_permission(container: Container) -> None:
    user = await make_user(container, role=RoleKey.REVIEWER)
    nobody = actor_with(user)
    assert await container.user_service().disable(nobody, user.id, None) == Err("auth.forbidden")


async def test_a_password_reset_retires_every_older_link(container: Container) -> None:
    admin = await make_user(container, "admin@example.test")
    user = await make_user(container, "rev@example.test", role=RoleKey.REVIEWER)
    first = await container.user_service().issue_reset_link(full_actor(admin), user.id)
    second = await container.user_service().issue_reset_link(full_actor(admin), user.id)
    assert isinstance(first, Ok) and isinstance(second, Ok)
    assert isinstance(
        await container.auth_service().reset_password(second.value.token, "a brand new password", None), Ok
    )
    assert await container.auth_service().reset_password(
        first.value.token, "another new password", None
    ) == Err("auth.reset_token_invalid")
