from pathlib import Path
from typing import Protocol

from reels.integrations.agent.models import AgentRun


class AgentClient(Protocol):
    async def run(self, command: str, workdir: Path, timeout_sec: int) -> AgentRun: ...
