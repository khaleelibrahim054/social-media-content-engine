import json
import shutil
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from reels.clock_protocol import Clock
from reels.constants.generation import (
    BYTES_PER_MB,
    CHECK_COMMAND,
    COMPOSE_COMMAND,
    ERRORS_FILE,
    SCRIPT_COMMAND,
)
from reels.constants.limits import (
    AGENT_OUTPUT_PREVIEW_LENGTH,
    FRAME_CHECK_RETRIES,
    SCRIPT_ERRORS_SHOWN,
    SCRIPT_RETRIES,
    THUMBNAIL_COUNT,
)
from reels.domain.script_schema import Script, check_script
from reels.dtos.generation import GeneratedMedia, GenerationInput
from reels.integrations.agent.client import AgentClient
from reels.integrations.errors import IntegrationError
from reels.integrations.media.client import MediaTools
from reels.integrations.renderer.client import RendererClient
from reels.integrations.storage.client import StorageClient
from reels.messages import message_for
from reels.result import Err, Result
from reels.services.generation_log import GenerationLog
from reels.services.generation_workdir import WorkdirBuilder
from reels.services.reel_lifecycle_service import ReelLifecycleService
from reels.services.settings_service import SettingsService
from reels.services.storage_keys import reel_media_key
from reels.services.voice_service import VoiceResult, VoiceService


@dataclass(frozen=True)
class _ScriptFile:
    script: Script
    raw: dict[str, Any]


class GenerationService:
    """`GenerateReel` / `RegenerateReel` (spec §7): script → voice → composition → render → frame check →
    store. A failing agent, voice or render raises (the job retries); an unusable script or composition is a
    final failure that has already failed the reel."""

    def __init__(
        self,
        lifecycle: ReelLifecycleService,
        settings: SettingsService,
        workdirs: WorkdirBuilder,
        voice: VoiceService,
        agent: AgentClient,
        renderer: RendererClient,
        media: MediaTools,
        storage: StorageClient,
        clock: Clock,
        agent_timeout_sec: int,
        telegram_max_video_mb: int,
        styles: list[str],
    ) -> None:
        self._lifecycle = lifecycle
        self._settings = settings
        self._workdirs = workdirs
        self._voice = voice
        self._agent = agent
        self._renderer = renderer
        self._media = media
        self._storage = storage
        self._clock = clock
        self._timeout = agent_timeout_sec
        self._max_video_bytes = telegram_max_video_mb * BYTES_PER_MB
        self._styles = styles

    async def generate(self, reel_id: uuid.UUID) -> Result[int]:
        """Returns the new version number."""
        begun = await self._lifecycle.begin_generation(reel_id)
        if isinstance(begun, Err):
            return begun
        job = begun.value
        runtime = await self._settings.current()
        log = GenerationLog(self._clock)
        voice_name = str(job.page_profile.get("voice", {}).get("name", ""))
        workdir = await self._workdirs.prepare(job, runtime.tts_voices, runtime.tts_emotions)
        if (
            voice_name not in runtime.tts_voices
        ):  # a voice is picked from the list, so this is a final failure
            return await self._fail(reel_id, "generation.unknown_voice", log, workdir)
        script = await self._write_script(workdir, runtime.tts_emotions, log)
        if script is None:
            return await self._fail(reel_id, "generation.invalid_script", log, workdir)
        voiced = await self._voice.voice(script.script, voice_name, workdir, runtime.scene_padding_sec)
        log.add(f"voice scenes={len(script.script.scenes)} synthesised={voiced.synthesised}")
        if not await self._compose(workdir, log):
            return await self._fail(reel_id, "generation.invalid_composition", log, workdir)
        problems = await self._render_and_check(workdir, log)
        media = await self._store(job, workdir, voiced, problems, log)
        changes = workdir / "CHANGES.md"
        summary = changes.read_text(encoding="utf-8").strip() if changes.exists() else None
        s = script.script
        done = await self._lifecycle.complete_generation(
            reel_id, script.raw, s.caption, s.hashtags, summary, media
        )
        if isinstance(done, Err):  # the reel moved on while rendering: do not leave orphan files behind
            await self._discard(job, media)
        return done

    # steps
    async def _write_script(
        self, workdir: Path, emotions: list[str], log: GenerationLog
    ) -> _ScriptFile | None:
        errors: list[str] = []
        for attempt in range(SCRIPT_RETRIES + 1):
            if errors:
                (workdir / ERRORS_FILE).write_text("\n".join(errors) + "\n", encoding="utf-8")
            await self._run(SCRIPT_COMMAND, workdir, log)
            raw, errors = self._read_script(workdir, emotions)
            log.add(f"script attempt={attempt + 1} errors={errors}")
            if raw is not None:
                (workdir / ERRORS_FILE).unlink(missing_ok=True)
                return raw
        return None

    def _read_script(self, workdir: Path, emotions: list[str]) -> tuple[_ScriptFile | None, list[str]]:
        try:
            raw = json.loads((workdir / "script.json").read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            return None, [f"script.json is missing or not valid JSON: {error}"]
        checked = check_script(raw, emotions, self._styles)
        if checked.script is None:
            return None, checked.errors[:SCRIPT_ERRORS_SHOWN]
        return _ScriptFile(checked.script, raw), []

    async def _compose(self, workdir: Path, log: GenerationLog) -> bool:
        self._wire_composition(workdir)  # the agent sees the real voice track and assets in its folder
        await self._run(COMPOSE_COMMAND, workdir, log)
        return self._wire_composition(workdir)

    @staticmethod
    def _wire_composition(workdir: Path) -> bool:
        """Gives the composition the voice track and the page assets (it may only use its own folder)."""
        composition = workdir / "composition"
        if not (composition / "index.html").is_file():
            return False
        (composition / "audio").mkdir(exist_ok=True)
        shutil.copy2(workdir / "audio" / "voice.wav", composition / "audio" / "voice.wav")
        if (workdir / "assets").is_dir():
            shutil.copytree(workdir / "assets", composition / "assets", dirs_exist_ok=True)
        return True

    async def _render_and_check(self, workdir: Path, log: GenerationLog) -> list[str]:
        problems: list[str] = []
        for attempt in range(FRAME_CHECK_RETRIES + 1):
            await self._render(workdir, log)
            problems = await self._check_frames(workdir, log)
            if not problems or attempt == FRAME_CHECK_RETRIES:
                break
            (workdir / ERRORS_FILE).write_text("\n".join(problems) + "\n", encoding="utf-8")
            try:
                if not await self._compose(workdir, log):
                    break
            except IntegrationError as error:  # keep the render we have, with its problems
                log.add(f"compose retry failed: {error}")
                break
        (workdir / ERRORS_FILE).unlink(missing_ok=True)
        return problems

    async def _render(self, workdir: Path, log: GenerationLog) -> None:
        video = workdir / "out" / "reel.mp4"
        video.unlink(missing_ok=True)
        (workdir / "out" / "preview.mp4").unlink(missing_ok=True)
        await self._renderer.render(workdir / "composition", video)
        if not video.is_file():
            raise IntegrationError(message_for("generation.render_missing"))
        await self._media.extract_frames(video, workdir / "thumbs", THUMBNAIL_COUNT)
        if video.stat().st_size > self._max_video_bytes:
            await self._media.compress_preview(video, workdir / "out" / "preview.mp4", self._max_video_bytes)
        log.add(f"render ok bytes={video.stat().st_size}")

    async def _check_frames(self, workdir: Path, log: GenerationLog) -> list[str]:
        """Advisory: a check that fails to run or writes nonsense never blocks the reel."""
        (workdir / "check.json").unlink(missing_ok=True)
        run = await self._agent.run(CHECK_COMMAND, workdir, self._timeout)
        log.agent(CHECK_COMMAND, run)
        try:
            data = json.loads((workdir / "check.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []
        if not isinstance(data, dict) or data.get("ok") is not False:
            return []
        found = data.get("problems")
        return [str(p) for p in found] if isinstance(found, list) else []

    async def _store(
        self,
        job: GenerationInput,
        workdir: Path,
        voiced: VoiceResult,
        problems: list[str],
        log: GenerationLog,
    ) -> GeneratedMedia:
        video = workdir / "out" / "reel.mp4"
        preview = workdir / "out" / "preview.mp4"
        key = self._key(job, "reel.mp4")
        await self._storage.put(key, video.read_bytes(), "video/mp4")
        preview_key = None
        if preview.is_file():
            preview_key = self._key(job, "preview.mp4")
            await self._storage.put(preview_key, preview.read_bytes(), "video/mp4")
        thumbnail_key = None
        for index in range(1, THUMBNAIL_COUNT + 1):
            thumb = workdir / "thumbs" / f"frame-{index}.jpg"
            thumb_key = self._key(job, f"thumb-{index}.jpg")
            await self._storage.put(thumb_key, thumb.read_bytes(), "image/jpeg")
            thumbnail_key = thumbnail_key or thumb_key
        log.add("stored")
        log_key = self._key(job, "generation.log")
        await self._storage.put(log_key, log.text().encode("utf-8"), "text/plain")
        return GeneratedMedia(
            durations=dict(voiced.durations),
            check_problems=problems,
            video_key=key,
            preview_key=preview_key,
            thumbnail_key=thumbnail_key,
            size_bytes=video.stat().st_size,
            duration_sec=await self._media.duration(video),
            generation_log_key=log_key,
        )

    # helpers
    async def _run(self, command: str, workdir: Path, log: GenerationLog) -> None:
        run = await self._agent.run(command, workdir, self._timeout)
        log.agent(command, run)
        if not run.ok:
            raise IntegrationError(f"agent {command} failed: {run.output[:AGENT_OUTPUT_PREVIEW_LENGTH]}")

    async def _discard(self, job: GenerationInput, media: GeneratedMedia) -> None:
        keys = [media.video_key, media.preview_key, media.generation_log_key]
        keys += [self._key(job, f"thumb-{i}.jpg") for i in range(1, THUMBNAIL_COUNT + 1)]
        for key in keys:
            if key:
                await self._storage.delete(key)

    async def _fail(self, reel_id: uuid.UUID, key: str, log: GenerationLog, workdir: Path) -> Result[int]:
        log.add(f"failed {key}")
        (workdir / "generation.log").write_text(log.text(), encoding="utf-8")
        await self._lifecycle.fail_generation(reel_id, message_for(key))
        return Err(key)

    def _key(self, job: GenerationInput, name: str) -> str:
        return reel_media_key(job.reel_id, job.version, name)
