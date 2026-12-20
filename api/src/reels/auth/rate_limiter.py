from collections import defaultdict, deque

from reels.clock_protocol import Clock


class LoginRateLimiter:
    """Sliding-window limiter per key (the client IP). In memory: one limiter per API process."""

    def __init__(self, clock: Clock, attempts: int, window_sec: int) -> None:
        self._clock = clock
        self._attempts = attempts
        self._window_sec = window_sec
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str) -> bool:
        """Records an attempt; False when the key has used up its attempts inside the window."""
        now = self._clock.now().timestamp()
        hits = self._hits[key]
        while hits and now - hits[0] >= self._window_sec:
            hits.popleft()
        if len(hits) >= self._attempts:
            return False
        hits.append(now)
        return True
