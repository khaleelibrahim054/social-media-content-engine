import json
import uuid
from pathlib import Path
from typing import Any

from reels.clock_protocol import Clock
from reels.constants.limits import AGENT_OUTPUT_PREVIEW_LENGTH
from reels.integrations.agent.client import AgentClient
from reels.integrations.errors import IntegrationError
from reels.messages import message_for
from reels.result import Err, Result
from reels.services.reel_lifecycle_service import ReelLifecycleService

SCRIPT_COMMAND = "/write-script"


class GenerationService:
    """`GenerateReel` / `RegenerateReel`. At this stage of the build the pipeline is the first step of spec §7
    only (inputs → agent writes `script.json` → a version row); voice, composition, render and storage are
    added by the generation-pipeline phase, which replaces `generate`'s body below the marked line."""

    def __init__(
        self,
        lifecycle: ReelLifecycleService,
        agent: AgentClient,
        clock: Clock,
        work_dir: Path,
        agent_timeout_sec: int,
    ) -> None:
        self._lifecycle = lifecycle
        self._agent = agent
        self._clock = clock
        self._work_dir = work_dir
        self._timeout = agent_timeout_sec

    async def generate(self, reel_id: uuid.UUID) -> Result[int]:
        """Returns the new version number. An `Err` is final and has already failed the reel; an agent or
        integration failure is raised so the job retries."""
        begun = await self._lifecycle.begin_generation(reel_id)
        if isinstance(begun, Err):
            return begun
        job = begun.value
        workdir = self._work_dir / str(reel_id) / f"v{job.version}"
        workdir.mkdir(parents=True, exist_ok=True)
        self._write(workdir / "page.json", {"name": job.page_name, "profile": job.page_profile})
        self._write(workdir / "brief.json", job.brief)
        self._write(
            workdir / "feedback.json",
            [
                {"version": f.version, "comment": f.comment, "created_at": f.created_at.isoformat()}
                for f in job.feedback
            ],
        )
        if job.previous is not None:
            (workdir / "previous").mkdir(exist_ok=True)
            self._write(workdir / "previous" / "script.json", job.previous.script)
        # --- the steps after the script (voice, composition, render, store) come with the pipeline phase ---
        run = await self._agent.run(SCRIPT_COMMAND, workdir, self._timeout)
        if not run.ok:
            raise IntegrationError(f"agent failed: {run.output[:AGENT_OUTPUT_PREVIEW_LENGTH]}")
        script = self._read_script(workdir)
        if script is None:
            await self._lifecycle.fail_generation(reel_id, message_for("generation.invalid_script"))
            return Err("generation.invalid_script")
        changes = workdir / "CHANGES.md"
        summary = changes.read_text(encoding="utf-8").strip() if changes.exists() else None
        done = await self._lifecycle.complete_generation(
            reel_id, script, str(script["caption"]), [str(t) for t in script["hashtags"]], summary
        )
        return done

    @staticmethod
    def _read_script(workdir: Path) -> dict[str, Any] | None:
        try:
            script = json.loads((workdir / "script.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        if not isinstance(script, dict):
            return None
        if not isinstance(script.get("caption"), str) or not isinstance(script.get("hashtags"), list):
            return None
        return script if isinstance(script.get("scenes"), list) and script["scenes"] else None

    @staticmethod
    def _write(path: Path, data: Any) -> None:
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
