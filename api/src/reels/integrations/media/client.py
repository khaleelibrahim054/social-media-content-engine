from pathlib import Path
from typing import Protocol


class MediaTools(Protocol):
    """Local audio/video helpers (ffmpeg). No external service, so there is no mode switch."""

    async def duration(self, path: Path) -> float: ...

    async def concat_audio(self, parts: list[tuple[Path, float]], out_path: Path) -> None:
        """Joins WAV files back to back, padding (or trimming) each to its given length in seconds."""
        ...

    async def extract_frames(self, video: Path, out_dir: Path, count: int) -> list[Path]:
        """`count` JPEG frames spread over the video (start, middle, end, ...), named `frame-<n>.jpg`."""
        ...

    async def compress_preview(self, video: Path, out_path: Path, max_bytes: int) -> None:
        """Re-encodes to a smaller MP4 that fits `max_bytes`."""
        ...
