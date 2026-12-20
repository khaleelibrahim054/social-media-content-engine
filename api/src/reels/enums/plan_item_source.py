from enum import StrEnum


class PlanItemSource(StrEnum):
    OWNER = "Owner"
    AGENT = "Agent"


LABELS: dict[PlanItemSource, str] = {
    PlanItemSource.OWNER: "enum.plan_item_source.owner",
    PlanItemSource.AGENT: "enum.plan_item_source.agent",
}
