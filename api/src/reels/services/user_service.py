import uuid
from datetime import timedelta

from reels.auth.actor import Actor
from reels.auth.password_hasher import PasswordHasher
from reels.auth.tokens import hash_token, new_token
from reels.clock_protocol import Clock
from reels.constants.audit_actions import AuditAction, AuditEntity
from reels.constants.limits import RESET_TOKEN_BYTES
from reels.constants.permissions import Permission, all_permissions
from reels.domain.auth_policy import AuthPolicy
from reels.domain.email import is_valid_email, normalize_email
from reels.domain.passwords import password_error
from reels.dtos.user import ResetLinkDto, UserCreateDto, UserDto, UserUpdateDto, user_dto
from reels.enums.role_key import RoleKey
from reels.enums.user_status import UserStatus
from reels.repositories.unit_of_work import UnitOfWork, UnitOfWorkFactory
from reels.result import Err, Ok, Result
from reels.services.audit_entries import audit_entry


class UserService:
    def __init__(
        self, uow_factory: UnitOfWorkFactory, clock: Clock, hasher: PasswordHasher, policy: AuthPolicy
    ) -> None:
        self._uow = uow_factory
        self._clock = clock
        self._hasher = hasher
        self._policy = policy

    async def list_users(self) -> list[UserDto]:
        async with self._uow() as uow:
            users = await uow.users.all_users()
            roles = await uow.users.roles_of([u.id for u in users])
            return [user_dto(u, roles[u.id]) for u in users]

    async def get_user(self, user_id: uuid.UUID) -> UserDto | None:
        async with self._uow() as uow:
            return await self._dto(uow, user_id)

    async def _dto(self, uow: UnitOfWork, user_id: uuid.UUID) -> UserDto | None:
        user = await uow.users.get(user_id)
        if user is None:
            return None
        return user_dto(user, (await uow.users.roles_of([user_id]))[user_id])

    async def _link(self, uow: UnitOfWork, user_id: uuid.UUID) -> ResetLinkDto:
        token = new_token(RESET_TOKEN_BYTES)
        expires_at = self._clock.now() + timedelta(minutes=self._policy.reset_token_ttl_minutes)
        await uow.reset_tokens.add(user_id, hash_token(token), expires_at)
        user = await self._dto(uow, user_id)
        assert user is not None
        return ResetLinkDto(user=user, token=token, expires_at=expires_at)

    async def create(self, actor: Actor, dto: UserCreateDto) -> Result[ResetLinkDto]:
        """Invites a user: they set their password through the one-time link returned here."""
        if not actor.can(Permission.USERS_MANAGE):
            return Err("auth.forbidden")
        email = normalize_email(dto.email)
        if not is_valid_email(email):
            return Err("users.email_invalid")
        async with self._uow() as uow:
            if await uow.users.get_by_email(email):
                return Err("users.email_exists")
            if await uow.roles.existing_ids(dto.role_ids) != set(dto.role_ids):
                return Err("roles.not_found")
            if await self._grants_owner(uow, actor, dto.role_ids):
                return Err("auth.forbidden")
            user = await uow.users.add(email, dto.name.strip(), UserStatus.INVITED, None)
            await uow.users.set_roles(user.id, dto.role_ids)
            link = await self._link(uow, user.id)
            data = {"email": email, "role_ids": [str(r) for r in dto.role_ids]}
            await uow.audit.add(audit_entry(actor, AuditAction.USER_CREATED, AuditEntity.USER, user.id, data))
            await uow.commit()
        return Ok(link)

    async def create_owner(self, email: str, name: str, password: str) -> Result[UserDto]:
        """Bootstrap for the CLI: an active user holding the Owner role. Done by the system actor."""
        email = normalize_email(email)
        if not is_valid_email(email):
            return Err("users.email_invalid")
        if (error := password_error(password)) is not None:
            return Err(error)
        actor = Actor.system()
        async with self._uow() as uow:
            if await uow.users.get_by_email(email):
                return Err("users.email_exists")
            owner = await uow.roles.get_by_system_key(RoleKey.OWNER)
            if owner is None:
                return Err("roles.not_found")
            user = await uow.users.add(
                email, name.strip(), UserStatus.ACTIVE, await self._hasher.hash(password)
            )
            await uow.users.set_roles(user.id, [owner.id])
            await uow.audit.add(
                audit_entry(
                    actor,
                    AuditAction.USER_CREATED,
                    AuditEntity.USER,
                    user.id,
                    {"email": email, "bootstrap": True},
                )
            )
            await uow.commit()
            dto = await self._dto(uow, user.id)
        assert dto is not None
        return Ok(dto)

    async def update(self, actor: Actor, user_id: uuid.UUID, dto: UserUpdateDto) -> Result[UserDto]:
        if not actor.can(Permission.USERS_MANAGE):
            return Err("auth.forbidden")
        async with self._uow() as uow:
            user = await uow.users.get(user_id)
            if user is None:
                return Err("users.not_found")
            if await self._target_is_protected_owner(uow, actor, user_id):
                return Err("auth.forbidden")
            changes: dict[str, object] = {}
            if dto.name is not None and dto.name.strip() != user.name:
                await uow.users.set_name(user_id, dto.name.strip())
                changes["name"] = dto.name.strip()
            if dto.role_ids is not None:
                if await uow.roles.existing_ids(dto.role_ids) != set(dto.role_ids):
                    return Err("roles.not_found")
                if await self._grants_owner(uow, actor, dto.role_ids):
                    return Err("auth.forbidden")
                if await self._loses_last_owner(uow, user_id, dto.role_ids):
                    return Err("users.last_owner")
                await uow.users.set_roles(user_id, dto.role_ids)
                changes["role_ids"] = [str(r) for r in dto.role_ids]
            await uow.audit.add(
                audit_entry(actor, AuditAction.USER_UPDATED, AuditEntity.USER, user_id, changes)
            )
            await uow.commit()
            updated = await self._dto(uow, user_id)
        assert updated is not None
        return Ok(updated)

    async def _grants_owner(self, uow: UnitOfWork, actor: Actor, role_ids: list[uuid.UUID]) -> bool:
        """True when the Owner role is being handed out by someone who is not themselves an Owner (holding the
        whole catalogue), so `users:manage` alone cannot be used to become Owner."""
        owner = await uow.roles.get_by_system_key(RoleKey.OWNER)
        if owner is None or owner.id not in role_ids:
            return False
        return not all_permissions() <= actor.permissions

    async def _target_is_protected_owner(self, uow: UnitOfWork, actor: Actor, user_id: uuid.UUID) -> bool:
        """True when the target holds the Owner role and the actor is not an Owner: `users:manage` alone
        must not reach an Owner's account (reset link, disable, rename, role change)."""
        owner = await uow.roles.get_by_system_key(RoleKey.OWNER)
        if owner is None or all_permissions() <= actor.permissions:
            return False
        return owner.id in {r.id for r in (await uow.users.roles_of([user_id]))[user_id]}

    async def _loses_last_owner(
        self, uow: UnitOfWork, user_id: uuid.UUID, new_role_ids: list[uuid.UUID]
    ) -> bool:
        """True when this change would leave the system without an active Owner."""
        owner = await uow.roles.get_by_system_key(RoleKey.OWNER)
        user = await uow.users.get(user_id)
        if owner is None or user is None or user.status is not UserStatus.ACTIVE:
            return False
        current = {r.id for r in (await uow.users.roles_of([user_id]))[user_id]}
        if owner.id not in current or owner.id in new_role_ids:
            return False
        return await uow.users.count_active_owners(excluding=user_id) == 0

    async def disable(self, actor: Actor, user_id: uuid.UUID, reason: str | None) -> Result[UserDto]:
        if not actor.can(Permission.USERS_MANAGE):
            return Err("auth.forbidden")
        async with self._uow() as uow:
            user = await uow.users.get(user_id)
            if user is None:
                return Err("users.not_found")
            if await self._target_is_protected_owner(uow, actor, user_id):
                return Err("auth.forbidden")
            if user.status is UserStatus.DISABLED:
                return Err("users.already_disabled")
            if await self._loses_last_owner(uow, user_id, []):
                return Err("users.last_owner")
            await uow.users.set_status(user_id, UserStatus.DISABLED)
            revoked = await uow.sessions.revoke_all_for_user(user_id)
            await uow.audit.add(
                audit_entry(
                    actor,
                    AuditAction.USER_DISABLED,
                    AuditEntity.USER,
                    user_id,
                    {"sessions_revoked": revoked},
                    reason,
                )
            )
            await uow.commit()
            updated = await self._dto(uow, user_id)
        assert updated is not None
        return Ok(updated)

    async def enable(self, actor: Actor, user_id: uuid.UUID) -> Result[UserDto]:
        if not actor.can(Permission.USERS_MANAGE):
            return Err("auth.forbidden")
        async with self._uow() as uow:
            user = await uow.users.get(user_id)
            if user is None:
                return Err("users.not_found")
            if await self._target_is_protected_owner(uow, actor, user_id):
                return Err("auth.forbidden")
            if user.status is not UserStatus.DISABLED:
                return Err("users.not_disabled")
            restored = UserStatus.ACTIVE if user.password_hash else UserStatus.INVITED
            await uow.users.set_status(user_id, restored)
            await uow.audit.add(audit_entry(actor, AuditAction.USER_ENABLED, AuditEntity.USER, user_id))
            await uow.commit()
            updated = await self._dto(uow, user_id)
        assert updated is not None
        return Ok(updated)

    async def issue_reset_link(self, actor: Actor, user_id: uuid.UUID) -> Result[ResetLinkDto]:
        if not actor.can(Permission.USERS_MANAGE):
            return Err("auth.forbidden")
        async with self._uow() as uow:
            user = await uow.users.get(user_id)
            if user is None:
                return Err("users.not_found")
            if await self._target_is_protected_owner(uow, actor, user_id):
                return Err("auth.forbidden")
            if user.status is UserStatus.DISABLED:
                return Err("users.disabled")
            link = await self._link(uow, user_id)
            await uow.audit.add(
                audit_entry(actor, AuditAction.USER_RESET_LINK_ISSUED, AuditEntity.USER, user_id)
            )
            await uow.commit()
        return Ok(link)
