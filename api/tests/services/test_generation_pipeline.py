"""The generation pipeline of spec §7, end to end with the Fakes (real ffmpeg for audio, video and frames)."""

import json
import subprocess
from datetime import timedelta
from pathlib import Path

from reels.auth.actor import Actor
from reels.container import Container
from reels.enums.reel_status import ReelStatus as S
from reels.integrations.agent.fake import FakeAgent
from reels.integrations.agent.models import AgentRun
from reels.integrations.errors import IntegrationError
from reels.integrations.storage.fake import FakeStorage
from reels.integrations.telegram.fake import FakeTelegram
from reels.integrations.tts.fake import FakeTts
from reels.repositories.page_repository import PageRecord
from reels.result import Ok
from tests.support.fixed_clock import FixedClock
from tests.support.reels import make_reel


async def _drain(container: Container) -> None:
    runner = container.job_runner()
    while await runner.run_once():
        pass


async def _generate(container: Container, clock: FixedClock, page: PageRecord):  # type: ignore[no-untyped-def]
    reel_id = await make_reel(container, page.id, S.PLANNED, clock.now() + timedelta(hours=10), 0)
    await container.scheduler_service().tick()
    await _drain(container)
    return reel_id


def _wav_duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return float(out)


def _probe(data: bytes, tmp: Path) -> dict:  # type: ignore[type-arg]
    path = tmp / "probe.mp4"
    path.write_bytes(data)
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return json.loads(out)  # type: ignore[no-any-return]


async def test_first_version_has_a_real_video_three_thumbnails_and_durations(
    container: Container,
    clock: FixedClock,
    page: PageRecord,
    storage: FakeStorage,
    tmp_path: Path,
) -> None:
    reel_id = await _generate(container, clock, page)
    detail = await container.reel_service().get_detail(reel_id)
    assert detail is not None and detail.reel.status is S.AWAITING_APPROVAL
    version = detail.versions[0]
    assert version.version == 1 and version.video_key and version.thumbnail_key
    info = _probe(storage.objects[version.video_key], tmp_path)
    assert {s["codec_type"] for s in info["streams"]} == {"video", "audio"}
    total = version.durations["total"]
    assert abs(float(info["format"]["duration"]) - total) < 0.3
    assert version.duration_sec is not None and abs(version.duration_sec - total) < 0.3
    assert version.size_bytes == len(storage.objects[version.video_key])
    thumbs = [k for k in storage.objects if k.startswith(f"reels/{reel_id}/v1/thumb-")]
    assert len(thumbs) == 3 and storage.content_types[thumbs[0]] == "image/jpeg"
    scene_total = sum(v for k, v in version.durations.items() if k != "total")
    assert abs(scene_total - total) < 0.01
    assert (
        version.generation_log_key
        and b"agent /write-script ok" in storage.objects[version.generation_log_key]
    )
    assert version.check_problems == []


async def test_voice_track_is_as_long_as_the_scenes_and_padded(
    container: Container, clock: FixedClock, page: PageRecord, tmp_path: Path
) -> None:
    reel_id = await _generate(container, clock, page)
    workdir = Path(container.settings.work_dir) / str(reel_id) / "v1"
    durations = json.loads((workdir / "durations.json").read_text())
    probe = _wav_duration(workdir / "audio" / "voice.wav")
    assert abs(probe - durations["total"]) < 0.05
    assert durations["1"] > 0.3  # audio + the 0.3 s padding
    assert (workdir / "composition" / "audio" / "voice.wav").is_file()
    assert len(list((workdir / "thumbs").glob("*.jpg"))) == 3


async def test_changes_resynthesise_only_the_changed_scene(
    container: Container, clock: FixedClock, page: PageRecord, owner: Actor
) -> None:
    assert isinstance(container.tts, FakeTts)
    reel_id = await _generate(container, clock, page)
    assert len(container.tts.calls) == 3
    assert isinstance(await container.reel_service().comment(owner, reel_id, 1, "shorter hook"), Ok)
    await _drain(container)
    assert len(container.tts.calls) == 4  # scene 1 only: scenes 2 and 3 came from the audio cache
    detail = await container.reel_service().get_detail(reel_id)
    assert detail is not None and detail.reel.current_version == 2
    assert detail.versions[1].video_key != detail.versions[0].video_key


async def test_a_scene_another_reel_already_voiced_is_reused(
    container: Container, clock: FixedClock, page: PageRecord
) -> None:
    assert isinstance(container.tts, FakeTts)
    await _generate(container, clock, page)
    first = len(container.tts.calls)
    second = await make_reel(container, page.id, S.PLANNED, clock.now() + timedelta(hours=11), 1)
    await container.scheduler_service().tick()
    await _drain(container)
    # the closing line is the same in both reels: only the two other scenes are synthesised
    assert len(container.tts.calls) == first + 2 and second is not None


async def test_missing_cached_audio_is_synthesised_again(
    container: Container, clock: FixedClock, page: PageRecord, owner: Actor, storage: FakeStorage
) -> None:
    assert isinstance(container.tts, FakeTts)
    reel_id = await _generate(container, clock, page)
    for key in [k for k in storage.objects if k.startswith("audio-cache/")]:
        del storage.objects[key]
    await container.reel_service().comment(owner, reel_id, 1, "again")
    await _drain(container)
    assert len(container.tts.calls) == 3 + 3


async def test_regeneration_starts_from_the_previous_composition_and_feedback(
    container: Container, clock: FixedClock, page: PageRecord, owner: Actor
) -> None:
    reel_id = await _generate(container, clock, page)
    await container.reel_service().comment(owner, reel_id, 1, "bigger logo")
    await _drain(container)
    workdir = Path(container.settings.work_dir) / str(reel_id) / "v2"
    assert (workdir / "previous" / "composition" / "index.html").is_file()
    assert (workdir / "previous" / "script.json").is_file()
    feedback = json.loads((workdir / "feedback.json").read_text())
    assert [f["comment"] for f in feedback] == ["bigger logo"]
    assert (workdir / "CLAUDE.md").is_file() and (workdir / ".claude" / "commands" / "compose.md").is_file()
    assert (workdir / "composition" / "fonts" / "fonts.css").is_file()


async def test_page_assets_reach_the_agent_and_the_composition(
    container: Container, clock: FixedClock, page: PageRecord, storage: FakeStorage
) -> None:
    key = f"pages/{page.id}/assets/logo.png"
    await storage.put(key, b"png-bytes", "image/png")
    async with container.unit_of_work() as uow:
        await uow.pages.update(page.id, profile={**page.profile, "assets": ["logo.png"]})
        await uow.commit()
    reel_id = await _generate(container, clock, page)
    workdir = Path(container.settings.work_dir) / str(reel_id) / "v1"
    assert (workdir / "assets" / "logo.png").read_bytes() == b"png-bytes"
    assert (workdir / "composition" / "assets" / "logo.png").read_bytes() == b"png-bytes"
    page_json = json.loads((workdir / "page.json").read_text())
    assert page_json["name"] == page.name and page_json["voice"]["name"] == "Thara"


class _ScriptedAgent(FakeAgent):
    """Breaks `/write-script` the first `bad_scripts` times and reports problems on `/check-frames`."""

    def __init__(self, bad_scripts: int = 0, problems: list[str] | None = None) -> None:
        super().__init__()
        self.bad_scripts = bad_scripts
        self.problems = problems or []
        self.errors_seen: list[str] = []

    async def run(self, command: str, workdir: Path, timeout_sec: int) -> AgentRun:
        errors = workdir / "agent_errors.txt"
        if errors.exists():
            self.errors_seen.append(errors.read_text())
        if command == "/write-script" and self.bad_scripts > 0:
            self.bad_scripts -= 1
            self.calls.append((command, workdir))
            (workdir / "script.json").write_text(json.dumps({"title": "x", "scenes": []}))
            return AgentRun(ok=True, output="{}", cost_usd=None, turns=None)
        run = await super().run(command, workdir, timeout_sec)
        if command == "/check-frames" and self.problems:
            (workdir / "check.json").write_text(json.dumps({"ok": False, "problems": self.problems}))
        return run


async def test_invalid_script_gets_one_retry_with_the_errors(
    container: Container, clock: FixedClock, page: PageRecord
) -> None:
    agent = _ScriptedAgent(bad_scripts=1)
    container.agent = agent
    reel_id = await _generate(container, clock, page)
    detail = await container.reel_service().get_detail(reel_id)
    assert detail is not None and detail.reel.status is S.AWAITING_APPROVAL
    assert [c for c, _ in agent.calls].count("/write-script") == 2
    assert any("caption must be a string" in e and "scenes has 0 entries" in e for e in agent.errors_seen)


async def test_script_invalid_twice_fails_the_reel_without_voice_or_render(
    container: Container, clock: FixedClock, page: PageRecord
) -> None:
    agent = _ScriptedAgent(bad_scripts=2)
    container.agent = agent
    reel_id = await _generate(container, clock, page)
    detail = await container.reel_service().get_detail(reel_id)
    assert (
        detail is not None
        and detail.reel.status is S.FAILED
        and "invalid script" in (detail.reel.last_error or "")
    )
    assert isinstance(container.tts, FakeTts) and container.tts.calls == []
    assert [c for c, _ in agent.calls if c != "/plan-week"] == ["/write-script", "/write-script"]


async def test_frame_problems_trigger_one_compose_retry_and_reach_telegram(
    container: Container, clock: FixedClock, page: PageRecord, telegram: FakeTelegram
) -> None:
    agent = _ScriptedAgent(problems=["Frame 2: text is inside the bottom 400 px"])
    container.agent = agent
    reel_id = await _generate(container, clock, page)
    commands = [c for c, _ in agent.calls]
    assert commands.count("/compose") == 2 and commands.count("/check-frames") == 2
    assert any("bottom 400 px" in e for e in agent.errors_seen)
    detail = await container.reel_service().get_detail(reel_id)
    assert detail is not None and detail.reel.status is S.AWAITING_APPROVAL
    assert detail.versions[0].check_problems == ["Frame 2: text is inside the bottom 400 px"]
    assert "bottom 400 px" in (telegram.calls[0].text or "")


async def test_a_composition_that_was_not_written_fails_the_reel(
    container: Container, clock: FixedClock, page: PageRecord
) -> None:
    class NoComposition(FakeAgent):
        async def run(self, command: str, workdir: Path, timeout_sec: int) -> AgentRun:
            if command == "/compose":
                (workdir / "composition" / "index.html").unlink()
                return AgentRun(ok=True, output="{}", cost_usd=None, turns=None)
            return await super().run(command, workdir, timeout_sec)

    container.agent = NoComposition()
    reel_id = await _generate(container, clock, page)
    detail = await container.reel_service().get_detail(reel_id)
    assert detail is not None and detail.reel.status is S.FAILED
    assert "composition" in (detail.reel.last_error or "")


async def test_a_large_render_gets_a_compressed_preview(
    container: Container, clock: FixedClock, page: PageRecord, storage: FakeStorage
) -> None:
    container.settings.telegram_max_video_mb = 0  # every render is "too large"
    reel_id = await _generate(container, clock, page)
    detail = await container.reel_service().get_detail(reel_id)
    assert detail is not None and detail.versions[0].preview_key
    assert detail.versions[0].preview_key in storage.objects


async def test_unknown_voice_fails_the_reel_before_any_agent_or_voice_work(
    container: Container, clock: FixedClock, page: PageRecord
) -> None:
    async with container.unit_of_work() as uow:
        await uow.pages.update(
            page.id, profile={**page.profile, "voice": {**page.profile["voice"], "name": "Nobody"}}
        )
        await uow.commit()
    agent = _ScriptedAgent()
    container.agent = agent
    reel_id = await _generate(container, clock, page)
    detail = await container.reel_service().get_detail(reel_id)
    assert detail is not None and detail.reel.status is S.FAILED
    assert "voice" in (detail.reel.last_error or "")
    assert [c for c, _ in agent.calls if c != "/plan-week"] == []
    assert isinstance(container.tts, FakeTts) and container.tts.calls == []


async def test_asset_names_from_the_profile_are_checked_and_missing_files_skipped(
    container: Container, clock: FixedClock, page: PageRecord, storage: FakeStorage
) -> None:
    await storage.put(f"pages/{page.id}/assets/ok.png", b"ok", "image/png")
    async with container.unit_of_work() as uow:
        names = ["../../escape.txt", "ok.png", "gone.png"]
        await uow.pages.update(page.id, profile={**page.profile, "assets": names})
        await uow.commit()
    reel_id = await _generate(container, clock, page)
    workdir = Path(container.settings.work_dir) / str(reel_id) / "v1"
    assert sorted(p.name for p in (workdir / "assets").iterdir()) == ["ok.png"]
    assert not (workdir.parent.parent / "escape.txt").exists()
    detail = await container.reel_service().get_detail(reel_id)
    assert detail is not None and detail.reel.status is S.AWAITING_APPROVAL


async def test_a_failing_render_is_retried_and_the_reel_fails_when_the_job_is_dead(
    container: Container, clock: FixedClock, page: PageRecord, storage: FakeStorage
) -> None:
    class Broken:
        calls = 0

        async def render(self, project_dir: Path, out_path: Path) -> None:
            Broken.calls += 1
            raise IntegrationError("chrome crashed")

    container.renderer = Broken()  # type: ignore[assignment]
    reel_id = await make_reel(container, page.id, S.PLANNED, clock.now() + timedelta(hours=10), 0)
    await container.scheduler_service().tick()
    for _ in range(container.settings.job_max_attempts + 1):
        await _drain(container)
        detail = await container.reel_service().get_detail(reel_id)
        assert detail is not None
        if detail.reel.status is S.FAILED:
            break
        assert detail.reel.status is S.GENERATING  # waiting for the retry
        clock.advance(hours=7)  # past the retry backoff
    assert detail.reel.status is S.FAILED and "chrome crashed" in (detail.reel.last_error or "")
    assert Broken.calls == container.settings.job_max_attempts
    assert not [k for k in storage.objects if k.startswith("reels/")]


async def test_media_is_removed_when_the_reel_moved_on_while_rendering(
    container: Container, clock: FixedClock, page: PageRecord, storage: FakeStorage
) -> None:
    reel_id = await make_reel(container, page.id, S.PLANNED, clock.now() + timedelta(hours=10), 0)
    real = container.renderer

    class DropsTheReel:
        async def render(self, project_dir: Path, out_path: Path) -> None:
            await real.render(project_dir, out_path)
            async with container.unit_of_work() as uow:
                await uow.reels.update(reel_id, status=S.DROPPED)
                await uow.commit()

    container.renderer = DropsTheReel()  # type: ignore[assignment]
    await container.scheduler_service().tick()
    await _drain(container)
    assert not [k for k in storage.objects if k.startswith(f"reels/{reel_id}/")]
