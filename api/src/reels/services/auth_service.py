import uuid
from datetime import timedelta

from reels.auth.actor import Actor
from reels.auth.authenticated import Authenticated
from reels.auth.password_hasher import PasswordHasher
from reels.auth.rate_limiter import LoginRateLimiter
from reels.auth.tokens import hash_token, new_token
from reels.clock_protocol import Clock
from reels.constants.audit_actions import AuditAction, AuditEntity
from reels.constants.limits import CSRF_TOKEN_BYTES, SECONDS_PER_HOUR, SESSION_TOKEN_BYTES, SESSION_TOUCH_SEC
from reels.domain.auth_policy import AuthPolicy
from reels.domain.email import normalize_email
from reels.domain.passwords import password_error
from reels.domain.permissions import effective_permissions
from reels.dtos.auth import LoginResult, MeDto
from reels.dtos.user import UserRecord, user_dto
from reels.enums.actor_kind import ActorKind
from reels.enums.user_status import UserStatus
from reels.repositories.unit_of_work import UnitOfWork, UnitOfWorkFactory
from reels.result import Err, Ok, Result
from reels.services.audit_entries import audit_entry

UNKNOWN_CLIENT = "unknown"


class AuthService:
    """Sign-in, sessions and password reset. Sessions are re-checked on every request, so disabling a user,
    resetting a password or changing a role takes effect at the next request."""

    def __init__(
        self,
        uow_factory: UnitOfWorkFactory,
        clock: Clock,
        hasher: PasswordHasher,
        policy: AuthPolicy,
        limiter: LoginRateLimiter,
    ) -> None:
        self._uow = uow_factory
        self._clock = clock
        self._hasher = hasher
        self._policy = policy
        self._limiter = limiter

    async def login(
        self, email: str, password: str, ip: str | None, user_agent: str | None
    ) -> Result[LoginResult]:
        if not self._limiter.allow(ip or UNKNOWN_CLIENT):
            return Err("auth.rate_limited")
        email = normalize_email(email)
        now = self._clock.now()
        actor = Actor(kind=ActorKind.USER, ip=ip)
        async with self._uow() as uow:
            user = await uow.users.get_by_email(email)
            if user and user.locked_until and user.locked_until > now:
                await self._failed(uow, actor, user, email, "locked")
                return Err("auth.locked")
            if not await self._hasher.verify(user.password_hash if user else None, password):
                await self._record_wrong_password(uow, actor, user, email)
                return Err("auth.invalid_credentials")
            assert user is not None  # a verified password implies a known user
            if user.status is not UserStatus.ACTIVE:
                await self._failed(uow, actor, user, email, "not_active")
                return Err("auth.account_disabled")
            token = new_token(SESSION_TOKEN_BYTES)
            expires_at = now + timedelta(hours=self._policy.session_ttl_hours)
            session = await uow.sessions.add(
                user.id, hash_token(token), new_token(CSRF_TOKEN_BYTES), expires_at, ip, user_agent
            )
            await uow.users.clear_failed_logins(user.id)
            user_actor = Actor(kind=ActorKind.USER, user_id=user.id, ip=ip)
            await uow.audit.add(audit_entry(user_actor, AuditAction.AUTH_SIGN_IN, AuditEntity.USER, user.id))
            me = await self._me(uow, user, session.csrf_token)
            await uow.commit()
        return Ok(
            LoginResult(
                session_token=token, max_age_sec=self._policy.session_ttl_hours * SECONDS_PER_HOUR, me=me
            )
        )

    async def _failed(
        self, uow: UnitOfWork, actor: Actor, user: UserRecord | None, email: str, why: str
    ) -> None:
        entity_id = user.id if user else None
        await uow.audit.add(
            audit_entry(
                actor,
                AuditAction.AUTH_SIGN_IN_FAILED,
                AuditEntity.USER if user else None,
                entity_id,
                {"email": email, "why": why},
            )
        )
        await uow.commit()

    async def _record_wrong_password(
        self, uow: UnitOfWork, actor: Actor, user: UserRecord | None, email: str
    ) -> None:
        if user is None:
            await self._failed(uow, actor, None, email, "unknown_email")
            return
        failures = user.failed_logins + 1
        locks = failures >= self._policy.max_failed_logins
        locked_until = self._clock.now() + timedelta(minutes=self._policy.lockout_minutes) if locks else None
        await uow.users.record_failed_login(user.id, 0 if locks else failures, locked_until)
        if locks:
            await uow.audit.add(
                audit_entry(actor, AuditAction.AUTH_LOCKED, AuditEntity.USER, user.id, {"email": email})
            )
        await self._failed(uow, actor, user, email, "wrong_password")

    async def _me(self, uow: UnitOfWork, user: UserRecord, csrf_token: str) -> MeDto:
        roles = (await uow.users.roles_of([user.id]))[user.id]
        is_owner, keys = await uow.roles.grants_for_user(user.id)
        permissions = effective_permissions(is_owner, keys)
        return MeDto(
            user=user_dto(user, roles),
            permissions=sorted(p.value for p in permissions),
            csrf_token=csrf_token,
        )

    async def authenticate(self, token: str, ip: str | None) -> Authenticated | None:
        """The signed-in user behind a session cookie, or None (unknown, expired, revoked or disabled)."""
        async with self._uow() as uow:
            session = await uow.sessions.get_live(hash_token(token))
            if session is None:
                return None
            user = await uow.users.get(session.user_id)
            if user is None or user.status is not UserStatus.ACTIVE:
                return None
            roles = (await uow.users.roles_of([user.id]))[user.id]
            is_owner, keys = await uow.roles.grants_for_user(user.id)
            if (self._clock.now() - session.last_seen_at).total_seconds() >= SESSION_TOUCH_SEC:
                await uow.sessions.touch(session.id)
                await uow.commit()
        actor = Actor(
            kind=ActorKind.USER, user_id=user.id, permissions=effective_permissions(is_owner, keys), ip=ip
        )
        return Authenticated(actor=actor, session=session, user=user_dto(user, roles))

    def me(self, auth: Authenticated) -> MeDto:
        permissions = sorted(p.value for p in auth.actor.permissions)
        return MeDto(user=auth.user, permissions=permissions, csrf_token=auth.session.csrf_token)

    async def logout(self, auth: Authenticated) -> None:
        async with self._uow() as uow:
            await uow.sessions.revoke(auth.session.id)
            await uow.audit.add(
                audit_entry(auth.actor, AuditAction.AUTH_SIGN_OUT, AuditEntity.USER, auth.actor.user_id)
            )
            await uow.commit()

    async def record_refusal(self, actor: Actor, action: AuditAction, data: dict[str, str]) -> None:
        """Audits a refused request (missing permission, bad CSRF token)."""
        async with self._uow() as uow:
            await uow.audit.add(audit_entry(actor, action, AuditEntity.USER, actor.user_id, data))
            await uow.commit()

    async def request_reset(self, email: str, ip: str | None) -> None:
        """Always answers the same, so e-mail addresses can't be probed. The request is audited; the owner
        issues the link from the Users screen (there is no e-mail integration)."""
        if not self._limiter.allow(f"reset:{ip or UNKNOWN_CLIENT}"):
            return
        email = normalize_email(email)
        async with self._uow() as uow:
            user = await uow.users.get_by_email(email)
            actor = Actor(kind=ActorKind.USER, user_id=user.id if user else None, ip=ip)
            entity_id = user.id if user else None
            await uow.audit.add(
                audit_entry(
                    actor,
                    AuditAction.AUTH_PASSWORD_RESET_REQUESTED,
                    AuditEntity.USER if user else None,
                    entity_id,
                    {"email": email},
                )
            )
            await uow.commit()

    async def reset_password(self, token: str, password: str, ip: str | None) -> Result[uuid.UUID]:
        if (error := password_error(password)) is not None:
            return Err(error)
        now = self._clock.now()
        async with self._uow() as uow:
            record = await uow.reset_tokens.get_by_hash(hash_token(token))
            if record is None or record.used_at is not None or record.expires_at <= now:
                return Err("auth.reset_token_invalid")
            user = await uow.users.get(record.user_id)
            if user is None or user.status is UserStatus.DISABLED:
                return Err("auth.reset_token_invalid")
            if not await uow.reset_tokens.mark_used(record.id):
                return Err("auth.reset_token_invalid")
            await uow.users.set_password(user.id, await self._hasher.hash(password))
            if user.status is UserStatus.INVITED:
                await uow.users.set_status(user.id, UserStatus.ACTIVE)
            await uow.sessions.revoke_all_for_user(user.id)
            await uow.reset_tokens.invalidate_all_for_user(user.id)
            actor = Actor(kind=ActorKind.USER, user_id=user.id, ip=ip)
            await uow.audit.add(
                audit_entry(actor, AuditAction.AUTH_PASSWORD_RESET, AuditEntity.USER, user.id)
            )
            await uow.commit()
        return Ok(user.id)
