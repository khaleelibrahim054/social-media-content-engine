import uuid
from dataclasses import dataclass, field

from reels.constants.permissions import Permission
from reels.enums.actor_kind import ActorKind


@dataclass(frozen=True, slots=True)
class Actor:
    """Who is doing something: a signed-in user, the Telegram owner (as a linked user), or the system."""

    kind: ActorKind
    user_id: uuid.UUID | None = None
    permissions: frozenset[Permission] = field(default_factory=frozenset)
    ip: str | None = None

    @staticmethod
    def system() -> "Actor":
        return Actor(kind=ActorKind.SYSTEM)

    def can(self, permission: Permission) -> bool:
        return permission in self.permissions
