import uuid

from reels.dtos.base import CamelModel


class SeedSummaryDto(CamelModel):
    page_id: uuid.UUID
    slots: int
    plan_items: int
    reels: int
    reviewer_email: str
    created: bool
