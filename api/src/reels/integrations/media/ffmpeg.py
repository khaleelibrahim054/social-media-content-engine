import asyncio
from pathlib import Path

from reels.constants.limits import FFMPEG_TIMEOUT_SEC, PREVIEW_AUDIO_KBPS, PREVIEW_MIN_VIDEO_KBPS
from reels.integrations.errors import IntegrationError

AUDIO_RATE = 44100


async def _run(program: str, *args: str) -> str:
    proc = await asyncio.create_subprocess_exec(
        program,
        *args,
        stdin=asyncio.subprocess.DEVNULL,  # ffmpeg polls stdin for keys and can stall on an inherited pipe
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        out, err = await asyncio.wait_for(proc.communicate(), FFMPEG_TIMEOUT_SEC)
    except TimeoutError as error:
        proc.kill()
        await proc.wait()
        raise IntegrationError(f"{program} timed out after {FFMPEG_TIMEOUT_SEC}s") from error
    if proc.returncode != 0:
        raise IntegrationError(f"{program} failed: {err.decode(errors='replace')[-500:]}")
    return out.decode(errors="replace")


class FfmpegTools:
    async def duration(self, path: Path) -> float:
        out = await _run(
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=nw=1:nk=1",
            str(path),
        )
        try:
            return float(out.strip())
        except ValueError as error:
            raise IntegrationError(f"cannot read the duration of {path.name}") from error

    async def concat_audio(self, parts: list[tuple[Path, float]], out_path: Path) -> None:
        if not parts:
            raise IntegrationError("nothing to concatenate")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        args: list[str] = ["-y", "-loglevel", "error"]
        filters: list[str] = []
        for index, (path, length) in enumerate(parts):
            args += ["-i", str(path)]
            filters.append(
                f"[{index}:a]aresample={AUDIO_RATE},aformat=channel_layouts=mono,"
                f"apad=whole_dur={length:.3f},atrim=0:{length:.3f}[a{index}]"
            )
        joined = "".join(f"[a{i}]" for i in range(len(parts)))
        filters.append(f"{joined}concat=n={len(parts)}:v=0:a=1[out]")
        args += ["-filter_complex", ";".join(filters), "-map", "[out]", str(out_path)]
        await _run("ffmpeg", *args)

    async def extract_frames(self, video: Path, out_dir: Path, count: int) -> list[Path]:
        out_dir.mkdir(parents=True, exist_ok=True)
        total = await self.duration(video)
        frames: list[Path] = []
        for index in range(count):
            at = 0.0 if count == 1 else min(total * index / (count - 1), max(total - 0.1, 0.0))
            target = out_dir / f"frame-{index + 1}.jpg"
            await _run(
                "ffmpeg", "-y", "-loglevel", "error", "-ss", f"{at:.3f}", "-i", str(video),
                "-frames:v", "1", "-q:v", "3", str(target),
            )  # fmt: skip
            frames.append(target)
        return frames

    async def compress_preview(self, video: Path, out_path: Path, max_bytes: int) -> None:
        total = await self.duration(video)
        budget_kbps = int(max_bytes * 8 / 1000 / max(total, 1.0) * 0.9)
        video_kbps = max(budget_kbps - PREVIEW_AUDIO_KBPS, PREVIEW_MIN_VIDEO_KBPS)
        await _run(
            "ffmpeg", "-y", "-loglevel", "error", "-i", str(video),
            "-vf", "scale=720:-2", "-c:v", "libx264", "-b:v", f"{video_kbps}k",
            "-maxrate", f"{video_kbps}k", "-bufsize", f"{video_kbps * 2}k", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", f"{PREVIEW_AUDIO_KBPS}k", "-movflags", "+faststart", str(out_path),
        )  # fmt: skip
