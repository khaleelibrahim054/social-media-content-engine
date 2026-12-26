"""Renders `studio/template` (2 Malayalam scenes) with the real HyperFrames CLI. Needs `npx` and Chromium, so
it only runs where both exist (`autopilot/verify.sh` runs it there)."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from reels.config import Settings
from reels.integrations.renderer.live import LiveRenderer

STUDIO = Path(__file__).resolve().parents[3] / "studio"
CHROME_DIRS = [Path.home() / ".cache" / "hyperframes" / "chrome", Path.home() / ".cache" / "ms-playwright"]
EXPECTED_SEC = 6.0

pytestmark = [
    pytest.mark.render,
    pytest.mark.skipif(
        shutil.which("npx") is None or not any(d.is_dir() for d in CHROME_DIRS),
        reason="needs npx and Chromium",
    ),
]


async def test_template_renders_to_a_1080x1920_mp4_with_visible_malayalam(tmp_path: Path) -> None:
    project = tmp_path / "composition"
    shutil.copytree(STUDIO / "template", project)
    out = tmp_path / "out" / "reel.mp4"
    await LiveRenderer(Settings.render_process_env(), 900).render(project, out)
    _assert_render(out, tmp_path)


def _assert_render(out: Path, tmp_path: Path) -> None:
    probe = json.loads(
        subprocess.run(
            ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(out)],
            capture_output=True,
            text=True,
            check=True,
        ).stdout  # fmt: skip
    )
    video = next(s for s in probe["streams"] if s["codec_type"] == "video")
    assert (video["width"], video["height"]) == (1080, 1920)
    assert abs(float(probe["format"]["duration"]) - EXPECTED_SEC) <= 0.2

    frame = tmp_path / "frame.png"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-ss", "1.5", "-i", str(out), "-frames:v", "1", str(frame)],
        check=True,
    )
    size = json.loads(
        subprocess.run(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(frame)],
            capture_output=True,
            text=True,
            check=True,
        ).stdout  # fmt: skip
    )["streams"][0]
    assert (size["width"], size["height"]) == (1080, 1920)
    pixels = subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-i", str(frame), "-vf", "scale=108:192",
         "-f", "rawvideo", "-pix_fmt", "gray", "-"],
        capture_output=True, check=True,
    ).stdout  # fmt: skip
    assert max(pixels) > 200, "the caption text is not visible in the frame"
