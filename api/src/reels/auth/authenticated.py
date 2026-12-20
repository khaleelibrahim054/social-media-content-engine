from dataclasses import dataclass

from reels.auth.actor import Actor
from reels.dtos.auth import SessionRecord
from reels.dtos.user import UserDto


@dataclass(frozen=True, slots=True)
class Authenticated:
    """The result of checking a session cookie: who, with which session, and the user to show in the UI."""

    actor: Actor
    session: SessionRecord
    user: UserDto
