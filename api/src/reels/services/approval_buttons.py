import secrets
from datetime import timedelta

from reels.clock_protocol import Clock
from reels.constants.limits import APPROVAL_TOKEN_LENGTH
from reels.constants.telegram import CALLBACK_PREFIX
from reels.enums.approval_action import ApprovalAction
from reels.integrations.telegram.models import Button
from reels.messages import message_for
from reels.repositories.reel_repository import ReelRecord
from reels.repositories.unit_of_work import UnitOfWork

type ButtonRows = list[list[tuple[str, ApprovalAction]]]  # (label key, action)


class ApprovalButtons:
    """Inline keyboards for a reel version. Each button carries `a:<token>`; the token maps to
    (reel, version, action) in the database, expires and works once."""

    def __init__(self, clock: Clock, token_ttl_hours: int) -> None:
        self._clock = clock
        self._ttl = timedelta(hours=token_ttl_hours)

    async def build(self, uow: UnitOfWork, reel: ReelRecord, rows: ButtonRows) -> list[list[Button]]:
        expires = self._clock.now() + self._ttl
        out: list[list[Button]] = []
        for row in rows:
            buttons: list[Button] = []
            for label_key, action in row:
                token = secrets.token_urlsafe(APPROVAL_TOKEN_LENGTH)[:APPROVAL_TOKEN_LENGTH]
                await uow.approval_tokens.add(token, reel.id, reel.current_version, action, expires)
                buttons.append(Button(label=message_for(label_key), data=f"{CALLBACK_PREFIX}{token}"))
            out.append(buttons)
        return out
