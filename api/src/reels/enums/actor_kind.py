from enum import StrEnum


class ActorKind(StrEnum):
    USER = "user"
    SYSTEM = "system"
    TELEGRAM = "telegram"


LABELS: dict[ActorKind, str] = {
    ActorKind.USER: "enum.actor_kind.user",
    ActorKind.SYSTEM: "enum.actor_kind.system",
    ActorKind.TELEGRAM: "enum.actor_kind.telegram",
}
