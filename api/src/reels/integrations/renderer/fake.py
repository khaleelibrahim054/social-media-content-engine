import asyncio
import json
from pathlib import Path

from reels.constants.limits import FFMPEG_TIMEOUT_SEC
from reels.integrations.errors import IntegrationError


class FakeRenderer:
    """Renders a ffmpeg test pattern (with the voice track, if present) instead of HyperFrames."""

    def __init__(self, size_divisor: int = 1) -> None:
        """`size_divisor` shrinks the 1080x1920 frame (tests use 4 to keep ffmpeg quick)."""
        self._width = 1080 // size_divisor
        self._height = 1920 // size_divisor
        self.calls: list[tuple[Path, Path]] = []

    @staticmethod
    def _duration(project_dir: Path) -> float:
        path = project_dir.parent / "durations.json"
        if not path.exists():
            return 2.0
        total = json.loads(path.read_text(encoding="utf-8")).get("total")
        if isinstance(total, bool) or not isinstance(total, int | float):
            return 2.0
        return float(total)

    async def render(self, project_dir: Path, out_path: Path) -> None:
        self.calls.append((project_dir, out_path))
        out_path.parent.mkdir(parents=True, exist_ok=True)
        duration = self._duration(project_dir)
        voice = project_dir.parent / "audio" / "voice.wav"
        args = [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            f"testsrc2=size={self._width}x{self._height}:rate=30",
        ]
        if voice.exists():
            args += ["-i", str(voice)]
        args += ["-t", f"{duration:.3f}", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p"]
        if voice.exists():
            args += ["-c:a", "aac", "-af", "apad"]
        args.append(str(out_path))
        proc = await asyncio.create_subprocess_exec(
            *args,
            stdin=asyncio.subprocess.DEVNULL,  # never share the worker's stdin with ffmpeg
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            _, err = await asyncio.wait_for(proc.communicate(), FFMPEG_TIMEOUT_SEC)
        except TimeoutError as error:
            proc.kill()
            await proc.wait()
            raise IntegrationError(f"ffmpeg timed out after {FFMPEG_TIMEOUT_SEC}s") from error
        if proc.returncode != 0:
            tail = err.decode(errors="replace")[-500:]
            raise IntegrationError(f"ffmpeg failed: {tail}")
