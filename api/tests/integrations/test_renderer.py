import json
import subprocess
from pathlib import Path

import pytest

from reels.integrations.errors import IntegrationError
from reels.integrations.renderer.fake import FakeRenderer


def _probe(path: Path) -> dict:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return json.loads(out)


async def test_render_default_duration(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    out = tmp_path / "out" / "reel.mp4"
    await FakeRenderer().render(project, out)
    info = _probe(out)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    assert (v["width"], v["height"]) == (1080, 1920)
    assert abs(float(info["format"]["duration"]) - 2.0) < 0.2


async def test_render_uses_durations_and_audio(tmp_path: Path) -> None:
    from reels.integrations.tts.fake import FakeTts

    project = tmp_path / "project"
    project.mkdir()
    (tmp_path / "durations.json").write_text(json.dumps({"total": 1.5}))
    (tmp_path / "audio").mkdir()
    (tmp_path / "audio" / "voice.wav").write_bytes(await FakeTts().synthesize("hello", "v", "n", None))
    out = tmp_path / "reel.mp4"
    await FakeRenderer().render(project, out)
    info = _probe(out)
    assert {s["codec_type"] for s in info["streams"]} == {"video", "audio"}
    assert abs(float(info["format"]["duration"]) - 1.5) < 0.2


async def test_render_failure_raises(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    (tmp_path / "audio").mkdir()
    (tmp_path / "audio" / "voice.wav").write_bytes(b"not a wav")
    with pytest.raises(IntegrationError):
        await FakeRenderer().render(project, tmp_path / "reel.mp4")
