from pathlib import Path

from reels.constants.limits import AGENT_OUTPUT_PREVIEW_LENGTH
from reels.integrations.errors import IntegrationError
from reels.integrations.process import run_in_group


class LiveRenderer:
    """HyperFrames CLI. `npm run render` in the project runs the version pinned in its `package.json`."""

    def __init__(self, env: dict[str, str], timeout_sec: int, npm: str = "npm") -> None:
        self._env = env
        self._timeout = timeout_sec
        self._npm = npm

    async def render(self, project_dir: Path, out_path: Path) -> None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        args = [self._npm, "run", "render", "--silent", "--", "--output", str(out_path.resolve()), "--quiet"]
        try:
            result = await run_in_group(args, project_dir, self._env, self._timeout)
        except FileNotFoundError as error:
            raise IntegrationError(f"{self._npm} was not found on PATH") from error
        if result.timed_out:
            raise IntegrationError(f"render timed out after {self._timeout}s")
        if result.returncode != 0:
            tail = (result.stderr or result.stdout)[-AGENT_OUTPUT_PREVIEW_LENGTH:]
            raise IntegrationError(f"render failed (exit {result.returncode}): {tail}")
        if not out_path.is_file():
            raise IntegrationError("render finished but wrote no file")
