import asyncio
import json
from pathlib import Path

from reels.integrations.errors import IntegrationError


class FakeRenderer:
    """Renders a ffmpeg test pattern (with the voice track, if present) instead of HyperFrames."""

    def __init__(self) -> None:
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
        args = ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=size=1080x1920:rate=30"]
        if voice.exists():
            args += ["-i", str(voice)]
        args += ["-t", f"{duration:.3f}", "-c:v", "libx264", "-pix_fmt", "yuv420p"]
        if voice.exists():
            args += ["-c:a", "aac", "-af", "apad"]
        args.append(str(out_path))
        proc = await asyncio.create_subprocess_exec(
            *args, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE
        )
        _, err = await proc.communicate()
        if proc.returncode != 0:
            tail = err.decode(errors="replace")[-500:]
            raise IntegrationError(f"ffmpeg failed: {tail}")
