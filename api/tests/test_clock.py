from datetime import UTC

from reels.clock import SystemClock
from tests.support.fixed_clock import FixedClock


def test_system_clock_is_timezone_aware_utc() -> None:
    now = SystemClock().now()
    assert now.tzinfo is UTC


def test_fixed_clock_advances() -> None:
    clock = FixedClock()
    start = clock.now()
    clock.advance(hours=2)
    assert (clock.now() - start).total_seconds() == 7200
