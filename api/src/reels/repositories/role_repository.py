import uuid

from sqlalchemy import delete, func, select, update

from reels.db.models.role import Role
from reels.db.models.role_permission import RolePermission
from reels.db.models.user_role import UserRole
from reels.dtos.role import RoleDto
from reels.enums.role_key import RoleKey
from reels.repositories.base_repository import BaseRepository


class RoleRepository(BaseRepository):
    async def _dto(self, role: Role) -> RoleDto:
        keys = await self._session.scalars(
            select(RolePermission.permission_key)
            .where(RolePermission.role_id == role.id)
            .order_by(RolePermission.permission_key)
        )
        users = await self._session.scalar(
            select(func.count()).select_from(UserRole).where(UserRole.role_id == role.id)
        )
        return RoleDto(
            id=role.id,
            name=role.name,
            system_key=RoleKey(role.system_key) if role.system_key else None,
            description=role.description,
            permissions=list(keys),
            user_count=int(users or 0),
        )

    async def _live(self, *conditions: object) -> list[Role]:
        rows = await self._session.scalars(
            select(Role).where(Role.deleted_at.is_(None), *conditions).order_by(Role.name)
        )  # type: ignore[arg-type]
        return list(rows)

    async def all_roles(self) -> list[RoleDto]:
        return [await self._dto(role) for role in await self._live()]

    async def get(self, role_id: uuid.UUID) -> RoleDto | None:
        roles = await self._live(Role.id == role_id)
        return await self._dto(roles[0]) if roles else None

    async def get_by_system_key(self, key: RoleKey) -> RoleDto | None:
        roles = await self._live(Role.system_key == key.value)
        return await self._dto(roles[0]) if roles else None

    async def name_taken(self, name: str, excluding: uuid.UUID | None = None) -> bool:
        roles = await self._live(Role.name == name)
        return any(role.id != excluding for role in roles)

    async def existing_ids(self, role_ids: list[uuid.UUID]) -> set[uuid.UUID]:
        if not role_ids:
            return set()
        rows = await self._session.scalars(
            select(Role.id).where(Role.id.in_(role_ids), Role.deleted_at.is_(None))
        )
        return set(rows)

    async def add(self, name: str, description: str, system_key: RoleKey | None) -> uuid.UUID:
        now = self._clock.now()
        role = Role(
            name=name,
            description=description,
            system_key=system_key.value if system_key else None,
            created_at=now,
            updated_at=now,
        )
        self._session.add(role)
        await self._session.flush()
        return role.id

    async def update(self, role_id: uuid.UUID, name: str, description: str) -> None:
        await self._session.execute(
            update(Role)
            .where(Role.id == role_id)
            .values(name=name, description=description, updated_at=self._clock.now())
        )

    async def set_permissions(self, role_id: uuid.UUID, keys: list[str]) -> None:
        now = self._clock.now()
        await self._session.execute(delete(RolePermission).where(RolePermission.role_id == role_id))
        for key in dict.fromkeys(keys):
            self._session.add(
                RolePermission(role_id=role_id, permission_key=key, created_at=now, updated_at=now)
            )
        await self._session.flush()

    async def soft_delete(self, role_id: uuid.UUID) -> None:
        now = self._clock.now()
        await self._session.execute(
            update(Role).where(Role.id == role_id).values(deleted_at=now, updated_at=now)
        )

    async def grants_for_user(self, user_id: uuid.UUID) -> tuple[bool, list[str]]:
        """(holds the Owner role, permission keys granted by the user's other roles)."""
        role_ids = (
            select(UserRole.role_id)
            .join(Role, Role.id == UserRole.role_id)
            .where(UserRole.user_id == user_id, Role.deleted_at.is_(None))
        )
        owner = await self._session.scalar(
            select(func.count())
            .select_from(Role)
            .where(Role.id.in_(role_ids), Role.system_key == RoleKey.OWNER.value)
        )
        keys = await self._session.scalars(
            select(RolePermission.permission_key).where(RolePermission.role_id.in_(role_ids)).distinct()
        )
        return bool(owner), list(keys)
