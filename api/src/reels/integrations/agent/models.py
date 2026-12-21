from dataclasses import dataclass


@dataclass(frozen=True)
class AgentRun:
    ok: bool
    output: str
    cost_usd: float | None
    turns: int | None
