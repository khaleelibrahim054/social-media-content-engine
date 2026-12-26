import subprocess
from pathlib import Path

import pytest

from reels.integrations.errors import IntegrationError
from reels.integrations.media.ffmpeg import FfmpegTools
from reels.integrations.tts.fake import FakeTts


async def _wav(path: Path, text: str) -> float:
    path.write_bytes(await FakeTts().synthesize(text, "v", "neutral", None))
    return await FfmpegTools().duration(path)


def _video(path: Path, seconds: int) -> None:
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=size=270x480:rate=10",
         "-f", "lavfi", "-i", "sine=frequency=300", "-t", str(seconds), "-shortest",
         "-pix_fmt", "yuv420p", str(path)],
        check=True,
    )  # fmt: skip


async def test_duration_of_a_wav(tmp_path: Path) -> None:
    assert abs(await _wav(tmp_path / "a.wav", "x" * 25) - 2.0) < 0.05


async def test_concat_pads_each_part_to_its_length(tmp_path: Path) -> None:
    tools = FfmpegTools()
    a = tmp_path / "a.wav"
    b = tmp_path / "b.wav"
    await _wav(a, "x" * 25)  # 2.0 s
    await _wav(b, "x" * 25)
    out = tmp_path / "out" / "voice.wav"
    await tools.concat_audio([(a, 2.5), (b, 3.0)], out)
    assert abs(await tools.duration(out) - 5.5) < 0.05


async def test_concat_trims_audio_longer_than_its_length(tmp_path: Path) -> None:
    a = tmp_path / "a.wav"
    await _wav(a, "x" * 25)
    await FfmpegTools().concat_audio([(a, 1.0)], tmp_path / "o.wav")
    assert abs(await FfmpegTools().duration(tmp_path / "o.wav") - 1.0) < 0.05


async def test_concat_without_parts_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(IntegrationError):
        await FfmpegTools().concat_audio([], tmp_path / "o.wav")


async def test_frames_are_spread_over_the_video(tmp_path: Path) -> None:
    video = tmp_path / "v.mp4"
    _video(video, 3)
    frames = await FfmpegTools().extract_frames(video, tmp_path / "thumbs", 3)
    assert [f.name for f in frames] == ["frame-1.jpg", "frame-2.jpg", "frame-3.jpg"]
    assert all(f.stat().st_size > 500 for f in frames)


async def test_preview_is_smaller_than_the_budget(tmp_path: Path) -> None:
    video = tmp_path / "v.mp4"
    _video(video, 3)
    out = tmp_path / "p.mp4"
    budget = 250_000
    await FfmpegTools().compress_preview(video, out, budget)
    assert 0 < out.stat().st_size < budget
    assert abs(await FfmpegTools().duration(out) - 3) < 0.5


async def test_a_broken_file_raises(tmp_path: Path) -> None:
    bad = tmp_path / "bad.mp4"
    bad.write_bytes(b"nope")
    with pytest.raises(IntegrationError):
        await FfmpegTools().duration(bad)
