from enum import Enum

from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import CITEXT

CIText = CITEXT  # case-insensitive text (e-mail, role names)


def enum_type(enum_class: type[Enum], name: str) -> SAEnum:
    """A StrEnum stored as varchar by value, guarded by a named CHECK constraint (no native PG enum)."""
    return SAEnum(
        enum_class,
        name=name,
        native_enum=False,
        create_constraint=True,
        length=32,
        validate_strings=True,
        values_callable=lambda members: [m.value for m in members],
    )
