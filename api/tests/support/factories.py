import uuid

from reels.auth.actor import Actor
from reels.auth.password_hasher import PasswordHasher
from reels.constants.permissions import Permission
from reels.container import Container
from reels.dtos.user import UserRecord
from reels.enums.actor_kind import ActorKind
from reels.enums.role_key import RoleKey
from reels.enums.user_status import UserStatus

PASSWORD = "correct horse battery"
OWNER_EMAIL = "owner@example.test"

_hasher = PasswordHasher(time_cost=1, memory_kib=8, parallelism=1)


async def make_user(
    container: Container,
    email: str = OWNER_EMAIL,
    role: RoleKey | None = RoleKey.OWNER,
    status: UserStatus = UserStatus.ACTIVE,
    password: str | None = PASSWORD,
    role_ids: list[uuid.UUID] | None = None,
) -> UserRecord:
    """A user straight in the database (bypassing the services, which are what the tests exercise)."""
    async with container.unit_of_work() as uow:
        hashed = await _hasher.hash(password) if password else None
        user = await uow.users.add(email, "[Claude QA] " + email.split("@")[0], status, hashed)
        ids = list(role_ids or [])
        if role is not None:
            found = await uow.roles.get_by_system_key(role)
            assert found is not None
            ids.append(found.id)
        await uow.users.set_roles(user.id, ids)
        await uow.commit()
    return user


def actor_with(user: UserRecord, *permissions: Permission) -> Actor:
    return Actor(kind=ActorKind.USER, user_id=user.id, permissions=frozenset(permissions))


def full_actor(user: UserRecord) -> Actor:
    return actor_with(user, *Permission)
