"""Parses a single-range `Range: bytes=a-b` header (what browsers send to seek in a video)."""

import re

_RANGE = re.compile(r"^bytes=(\d*)-(\d*)$")


def parse_range(header: str | None, size: int) -> tuple[int, int] | None:
    """Inclusive `(start, end)` for a satisfiable single range, or None (serve the whole body).
    Raises `ValueError` when the range is well-formed but outside the body (answer 416)."""
    if not header:
        return None
    match = _RANGE.match(header.strip())
    if match is None or (not match.group(1) and not match.group(2)):
        return None
    first, last = match.groups()
    if not first:  # suffix: the last N bytes
        count = int(last)
        if count == 0:
            raise ValueError("empty suffix range")
        return max(size - count, 0), size - 1
    start = int(first)
    end = min(int(last), size - 1) if last else size - 1
    if start >= size or start > end:
        raise ValueError("range not satisfiable")
    return start, end
