import json
import shutil
import uuid
from pathlib import Path
from typing import Any

from reels.constants.limits import ASSET_NAME_PATTERN
from reels.domain.domain_re import matches
from reels.dtos.generation import GenerationInput
from reels.integrations.errors import IntegrationError, StorageNotFoundError
from reels.integrations.storage.client import StorageClient
from reels.services.storage_keys import page_asset_key


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


class WorkdirBuilder:
    """Creates a run's folder `WORK_DIR/<reel_id>/v<n>/` from `studio/template/` and `studio/agent/` and
    writes the input files of spec §7 (page, brief, feedback, voices, previous/, assets/)."""

    def __init__(
        self,
        studio_dir: Path,
        work_dir: Path,
        storage: StorageClient,
        styles: list[str],
    ) -> None:
        self._template = studio_dir / "template"
        self._agent = studio_dir / "agent"
        self._work_dir = work_dir
        self._storage = storage
        self._styles = styles

    def path_for(self, reel_id: uuid.UUID, version: int) -> Path:
        return self._work_dir / str(reel_id) / f"v{version}"

    async def prepare(self, job: GenerationInput, voices: list[str], emotions: list[str]) -> Path:
        for source in (self._template, self._agent):
            if not source.is_dir():
                raise IntegrationError(f"studio folder is missing: {source}")
        workdir = self.path_for(job.reel_id, job.version)
        if workdir.exists():  # a retry starts clean: the same inputs give the same outputs
            shutil.rmtree(workdir)
        shutil.copytree(self._agent, workdir)
        shutil.copytree(self._template, workdir / "composition")
        write_json(workdir / "page.json", {"name": job.page_name, **job.page_profile})
        write_json(workdir / "brief.json", job.brief)
        write_json(
            workdir / "feedback.json",
            [
                {"version": f.version, "comment": f.comment, "created_at": f.created_at.isoformat()}
                for f in job.feedback
            ],
        )
        write_json(workdir / "voices.json", {"voices": voices, "emotions": emotions, "styles": self._styles})
        self._add_previous(workdir, job)
        await self._add_assets(workdir, job)
        return workdir

    def _add_previous(self, workdir: Path, job: GenerationInput) -> None:
        if job.previous is None:
            return
        write_json(workdir / "previous" / "script.json", job.previous.script)
        composition = self.path_for(job.reel_id, job.previous.version) / "composition"
        if composition.is_dir():  # kept for WORK_DIR_RETENTION_DAYS; later the agent starts from the template
            shutil.copytree(composition, workdir / "previous" / "composition")

    async def _add_assets(self, workdir: Path, job: GenerationInput) -> None:
        (workdir / "assets").mkdir(exist_ok=True)
        for name in job.page_profile.get("assets", []):
            if not matches(ASSET_NAME_PATTERN, str(name)):  # the profile is data: never trust it as a path
                continue
            try:
                data = await self._storage.get(page_asset_key(job.page_id, str(name)))
            except StorageNotFoundError:  # an asset deleted from storage is skipped, not fatal
                continue
            (workdir / "assets" / str(name)).write_bytes(data)
