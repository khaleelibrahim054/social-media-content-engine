from pydantic import BaseModel, ConfigDict, Field

from reels.constants.limits import PLAN_ITEM_TEXT_MAX_LENGTH, REEL_LENGTH_MAX_SEC, REEL_LENGTH_MIN_SEC


class PlanProposal(BaseModel):
    """One item of the planning agent's `plan.json`."""

    model_config = ConfigDict(extra="ignore")
    title: str = Field(min_length=1, max_length=255)
    goal: str = Field(default="", max_length=PLAN_ITEM_TEXT_MAX_LENGTH)
    hook: str = Field(default="", max_length=PLAN_ITEM_TEXT_MAX_LENGTH)
    topic: str = Field(default="", max_length=255)
    length_sec: int = Field(ge=REEL_LENGTH_MIN_SEC, le=REEL_LENGTH_MAX_SEC)
    slot_id: str
