import uuid
from datetime import datetime

from sqlalchemy import delete, func, select, update

from reels.db.models.role import Role
from reels.db.models.user import User
from reels.db.models.user_role import UserRole
from reels.dtos.role import RoleSummaryDto
from reels.dtos.user import UserRecord
from reels.enums.role_key import RoleKey
from reels.enums.user_status import UserStatus
from reels.repositories.base_repository import BaseRepository


def _record(user: User) -> UserRecord:
    return UserRecord(
        id=user.id,
        email=user.email,
        name=user.name,
        status=user.status,
        password_hash=user.password_hash,
        failed_logins=user.failed_logins,
        locked_until=user.locked_until,
        telegram_user_id=user.telegram_user_id,
        created_at=user.created_at,
    )


class UserRepository(BaseRepository):
    async def add(self, email: str, name: str, status: UserStatus, password_hash: str | None) -> UserRecord:
        now = self._clock.now()
        user = User(
            email=email, name=name, status=status, password_hash=password_hash, created_at=now, updated_at=now
        )
        self._session.add(user)
        await self._session.flush()
        return _record(user)

    async def get(self, user_id: uuid.UUID) -> UserRecord | None:
        user = await self._session.scalar(select(User).where(User.id == user_id, User.deleted_at.is_(None)))
        return _record(user) if user else None

    async def get_by_email(self, email: str) -> UserRecord | None:
        user = await self._session.scalar(select(User).where(User.email == email, User.deleted_at.is_(None)))
        return _record(user) if user else None

    async def get_by_telegram_id(self, telegram_user_id: int) -> UserRecord | None:
        user = await self._session.scalar(
            select(User).where(User.telegram_user_id == telegram_user_id, User.deleted_at.is_(None))
        )
        return _record(user) if user else None

    async def set_telegram_user_id(self, user_id: uuid.UUID, telegram_user_id: int | None) -> None:
        await self._set(user_id, telegram_user_id=telegram_user_id)

    async def all_users(self) -> list[UserRecord]:
        rows = await self._session.scalars(select(User).where(User.deleted_at.is_(None)).order_by(User.email))
        return [_record(u) for u in rows]

    async def _set(self, user_id: uuid.UUID, **values: object) -> None:
        await self._session.execute(
            update(User).where(User.id == user_id).values(updated_at=self._clock.now(), **values)
        )

    async def set_name(self, user_id: uuid.UUID, name: str) -> None:
        await self._set(user_id, name=name)

    async def set_status(self, user_id: uuid.UUID, status: UserStatus) -> None:
        await self._set(user_id, status=status)

    async def set_password(self, user_id: uuid.UUID, password_hash: str) -> None:
        await self._set(user_id, password_hash=password_hash, failed_logins=0, locked_until=None)

    async def record_failed_login(
        self, user_id: uuid.UUID, failed_logins: int, locked_until: datetime | None
    ) -> None:
        await self._set(user_id, failed_logins=failed_logins, locked_until=locked_until)

    async def clear_failed_logins(self, user_id: uuid.UUID) -> None:
        await self._set(user_id, failed_logins=0, locked_until=None)

    async def roles_of(self, user_ids: list[uuid.UUID]) -> dict[uuid.UUID, list[RoleSummaryDto]]:
        result: dict[uuid.UUID, list[RoleSummaryDto]] = {user_id: [] for user_id in user_ids}
        if not user_ids:
            return result
        rows = await self._session.execute(
            select(UserRole.user_id, Role)
            .join(Role, Role.id == UserRole.role_id)
            .where(UserRole.user_id.in_(user_ids), Role.deleted_at.is_(None))
            .order_by(Role.name)
        )
        for user_id, role in rows:
            key = RoleKey(role.system_key) if role.system_key else None
            result[user_id].append(RoleSummaryDto(id=role.id, name=role.name, system_key=key))
        return result

    async def set_roles(self, user_id: uuid.UUID, role_ids: list[uuid.UUID]) -> None:
        now = self._clock.now()
        await self._session.execute(delete(UserRole).where(UserRole.user_id == user_id))
        for role_id in dict.fromkeys(role_ids):
            self._session.add(UserRole(user_id=user_id, role_id=role_id, created_at=now, updated_at=now))
        await self._session.flush()

    async def count_active_owners(self, excluding: uuid.UUID | None = None) -> int:
        """Active users holding the Owner role, optionally not counting one user."""
        statement = (
            select(func.count(func.distinct(User.id)))
            .join(UserRole, UserRole.user_id == User.id)
            .join(Role, Role.id == UserRole.role_id)
            .where(
                User.deleted_at.is_(None),
                User.status == UserStatus.ACTIVE,
                Role.deleted_at.is_(None),
                Role.system_key == RoleKey.OWNER.value,
            )
        )
        if excluding:
            statement = statement.where(User.id != excluding)
        return int(await self._session.scalar(statement) or 0)
