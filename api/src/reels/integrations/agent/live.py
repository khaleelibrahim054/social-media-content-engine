import json
from pathlib import Path

from reels.constants.limits import AGENT_OUTPUT_PREVIEW_LENGTH
from reels.integrations.agent.models import AgentRun
from reels.integrations.process import run_in_group


class LiveAgent:
    """Claude Code CLI, headless: `claude -p "<command>" --output-format json` with `cwd=workdir`. The secret
    (`CLAUDE_CODE_OAUTH_TOKEN` or `ANTHROPIC_API_KEY`) is in `env`, built by the config."""

    def __init__(self, env: dict[str, str], max_turns: int, executable: str = "claude") -> None:
        self._env = env
        self._max_turns = max_turns
        self._executable = executable

    async def run(self, command: str, workdir: Path, timeout_sec: int) -> AgentRun:
        args = [
            self._executable,
            "-p",
            command,
            "--output-format",
            "json",
            "--dangerously-skip-permissions",
            "--max-turns",
            str(self._max_turns),
        ]
        try:
            result = await run_in_group(args, workdir, self._env, timeout_sec)
        except FileNotFoundError:
            return AgentRun(
                ok=False, output=f"{self._executable} was not found on PATH", cost_usd=None, turns=None
            )
        if result.timed_out:
            return AgentRun(ok=False, output=f"timed out after {timeout_sec}s", cost_usd=None, turns=None)
        if result.returncode != 0:
            tail = (result.stderr or result.stdout)[-AGENT_OUTPUT_PREVIEW_LENGTH:]
            return AgentRun(
                ok=False, output=f"exit code {result.returncode}: {tail}", cost_usd=None, turns=None
            )
        try:
            data = json.loads(result.stdout)
        except ValueError:
            return AgentRun(
                ok=False,
                output=f"not valid JSON: {result.stdout[:AGENT_OUTPUT_PREVIEW_LENGTH]}",
                cost_usd=None,
                turns=None,
            )
        if not isinstance(data, dict):
            return AgentRun(ok=False, output="unexpected output shape", cost_usd=None, turns=None)
        cost = data.get("total_cost_usd")
        turns = data.get("num_turns")
        return AgentRun(
            ok=data.get("is_error") is not True,
            output=result.stdout,
            cost_usd=float(cost) if isinstance(cost, int | float) else None,
            turns=int(turns) if isinstance(turns, int) else None,
        )
