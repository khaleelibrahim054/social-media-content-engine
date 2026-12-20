import uuid

from reels.auth.actor import Actor
from reels.clock_protocol import Clock
from reels.constants.audit_actions import AuditAction, AuditEntity
from reels.constants.permissions import PERMISSION_LABELS, REVIEWER_PERMISSIONS, Permission
from reels.domain.permissions import unknown_permission_keys
from reels.dtos.role import PermissionDto, RoleDto, RoleWriteDto
from reels.enums.role_key import RoleKey
from reels.repositories.unit_of_work import UnitOfWorkFactory
from reels.result import Err, Ok, Result
from reels.services.audit_entries import audit_entry

SYSTEM_ROLES: dict[RoleKey, tuple[str, str]] = {
    RoleKey.OWNER: ("Owner", "Everything, including permissions added later."),
    RoleKey.REVIEWER: ("Reviewer", "Reviews and approves reels."),
}


class RoleService:
    def __init__(self, uow_factory: UnitOfWorkFactory, clock: Clock) -> None:
        self._uow = uow_factory
        self._clock = clock

    def catalogue(self) -> list[PermissionDto]:
        return [PermissionDto(key=p.value, label_key=PERMISSION_LABELS[p]) for p in Permission]

    async def list_roles(self) -> list[RoleDto]:
        async with self._uow() as uow:
            return await uow.roles.all_roles()

    async def get_role(self, role_id: uuid.UUID) -> RoleDto | None:
        async with self._uow() as uow:
            return await uow.roles.get(role_id)

    async def ensure_system_roles(self) -> None:
        """Creates the seeded Owner and Reviewer roles when missing. Existing roles are never overwritten
        (they are editable on screen). Owner holds every permission by rule, not by stored rows."""
        actor = Actor.system()
        async with self._uow() as uow:
            created: list[str] = []
            for key, (name, description) in SYSTEM_ROLES.items():
                if await uow.roles.get_by_system_key(key):
                    continue
                role_id = await uow.roles.add(name, description, key)
                if key is RoleKey.REVIEWER:
                    await uow.roles.set_permissions(role_id, sorted(p.value for p in REVIEWER_PERMISSIONS))
                created.append(key.value)
                await uow.audit.add(
                    audit_entry(
                        actor,
                        AuditAction.ROLE_CREATED,
                        AuditEntity.ROLE,
                        role_id,
                        {"name": name, "seeded": True},
                    )
                )
            if created:
                await uow.commit()

    async def create(self, actor: Actor, dto: RoleWriteDto) -> Result[RoleDto]:
        if not actor.can(Permission.ROLES_MANAGE):
            return Err("auth.forbidden")
        if unknown_permission_keys(dto.permissions):
            return Err("roles.unknown_permission")
        name = dto.name.strip()
        async with self._uow() as uow:
            if await uow.roles.name_taken(name):
                return Err("roles.name_exists")
            role_id = await uow.roles.add(name, dto.description, None)
            await uow.roles.set_permissions(role_id, dto.permissions)
            data = {"name": name, "permissions": sorted(dto.permissions)}
            await uow.audit.add(audit_entry(actor, AuditAction.ROLE_CREATED, AuditEntity.ROLE, role_id, data))
            await uow.commit()
            role = await uow.roles.get(role_id)
        assert role is not None
        return Ok(role)

    async def update(self, actor: Actor, role_id: uuid.UUID, dto: RoleWriteDto) -> Result[RoleDto]:
        if not actor.can(Permission.ROLES_MANAGE):
            return Err("auth.forbidden")
        if unknown_permission_keys(dto.permissions):
            return Err("roles.unknown_permission")
        name = dto.name.strip()
        async with self._uow() as uow:
            role = await uow.roles.get(role_id)
            if role is None:
                return Err("roles.not_found")
            if role.system_key is RoleKey.OWNER or (role.system_key and name != role.name):
                return Err("roles.system_locked")
            if await uow.roles.name_taken(name, excluding=role_id):
                return Err("roles.name_exists")
            await uow.roles.update(role_id, name, dto.description)
            await uow.roles.set_permissions(role_id, dto.permissions)
            data = {"before": sorted(role.permissions), "after": sorted(dto.permissions), "name": name}
            await uow.audit.add(audit_entry(actor, AuditAction.ROLE_UPDATED, AuditEntity.ROLE, role_id, data))
            await uow.commit()
            updated = await uow.roles.get(role_id)
        assert updated is not None
        return Ok(updated)

    async def delete(self, actor: Actor, role_id: uuid.UUID) -> Result[None]:
        if not actor.can(Permission.ROLES_MANAGE):
            return Err("auth.forbidden")
        async with self._uow() as uow:
            role = await uow.roles.get(role_id)
            if role is None:
                return Err("roles.not_found")
            if role.system_key:
                return Err("roles.system_locked")
            if role.user_count:
                return Err("roles.in_use")
            await uow.roles.soft_delete(role_id)
            await uow.audit.add(
                audit_entry(actor, AuditAction.ROLE_DELETED, AuditEntity.ROLE, role_id, {"name": role.name})
            )
            await uow.commit()
        return Ok(None)
