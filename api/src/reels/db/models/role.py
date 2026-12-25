from sqlalchemy import Index, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from reels.db.base import Entity
from reels.db.types import CIText


class Role(Entity):
    __tablename__ = "roles"
    __table_args__ = (
        Index("uq_roles_name_live", "name", unique=True, postgresql_where=text("deleted_at IS NULL")),
        Index(
            "uq_roles_system_key_live",
            "system_key",
            unique=True,
            postgresql_where=text("deleted_at IS NULL AND system_key IS NOT NULL"),
        ),
    )

    name: Mapped[str] = mapped_column(CIText())
    system_key: Mapped[str | None] = mapped_column(String(32), default=None)
    description: Mapped[str] = mapped_column(Text, default="")
