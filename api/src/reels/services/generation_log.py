from reels.clock_protocol import Clock
from reels.constants.limits import AGENT_OUTPUT_PREVIEW_LENGTH
from reels.integrations.agent.models import AgentRun


class GenerationLog:
    """The text of `generation.log`: one line per step, the agent's cost and turns included."""

    def __init__(self, clock: Clock) -> None:
        self._clock = clock
        self._lines: list[str] = []

    def add(self, text: str) -> None:
        self._lines.append(f"{self._clock.now().isoformat()} {text}")

    def agent(self, command: str, run: AgentRun) -> None:
        state = "ok" if run.ok else "FAILED"
        self.add(
            f"agent {command} {state} cost_usd={run.cost_usd} turns={run.turns} "
            f"output={run.output[:AGENT_OUTPUT_PREVIEW_LENGTH]!r}"
        )

    def text(self) -> str:
        return "\n".join(self._lines) + "\n"
