import uuid

from reels.dtos.base import CamelModel


class IdDto(CamelModel):
    id: uuid.UUID


class OkDto(CamelModel):
    ok: bool = True
