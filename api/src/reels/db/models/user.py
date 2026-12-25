from datetime import datetime

from sqlalchemy import BigInteger, CheckConstraint, DateTime, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from reels.constants.limits import NAME_MAX_LENGTH
from reels.db.base import Entity
from reels.db.types import CIText, enum_type
from reels.enums.user_status import UserStatus


class User(Entity):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("failed_logins >= 0", name="failed_logins_non_negative"),
        Index("ix_users_status", "status"),
    )

    email: Mapped[str] = mapped_column(CIText(), unique=True)
    name: Mapped[str] = mapped_column(String(NAME_MAX_LENGTH))
    password_hash: Mapped[str | None] = mapped_column(String(255), default=None)
    status: Mapped[UserStatus] = mapped_column(
        enum_type(UserStatus, "user_status"), default=UserStatus.INVITED
    )
    failed_logins: Mapped[int] = mapped_column(default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    telegram_user_id: Mapped[int | None] = mapped_column(BigInteger, unique=True, default=None)
