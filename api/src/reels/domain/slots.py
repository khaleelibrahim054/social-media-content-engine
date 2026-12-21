"""Posting-slot arithmetic (spec §6). Pure functions over weekly slots in a page's timezone."""

from collections.abc import Collection, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta
from zoneinfo import ZoneInfo


@dataclass(frozen=True, slots=True)
class SlotSpec:
    weekday: int  # 0 = Monday
    local_time: time


def occurrences(slots: Collection[SlotSpec], timezone: str, after: datetime, days: int) -> Iterator[datetime]:
    """Every slot start strictly after `after`, within `days` local days of it, as UTC, ascending."""
    zone = ZoneInfo(timezone)
    start_day = after.astimezone(zone).date()
    found: list[datetime] = []
    for offset in range(days + 1):
        day = start_day + timedelta(days=offset)
        for slot in slots:
            if slot.weekday != day.weekday():
                continue
            moment = datetime.combine(day, slot.local_time, tzinfo=zone).astimezone(UTC)
            if moment > after:
                found.append(moment)
    yield from sorted(set(found))


def free_slots(
    slots: Collection[SlotSpec], timezone: str, after: datetime, days: int, taken: Collection[datetime]
) -> list[datetime]:
    """Slot starts within the horizon not already used by another reel."""
    taken_utc = {t.astimezone(UTC) for t in taken}
    return [o for o in occurrences(slots, timezone, after, days) if o not in taken_utc]


def next_free_slot(
    slots: Collection[SlotSpec], timezone: str, after: datetime, taken: Collection[datetime], search_days: int
) -> datetime | None:
    """The first slot after `after` that no other reel holds, or None when the page has no active slot
    (or none within `search_days`)."""
    free = free_slots(slots, timezone, after, search_days, taken)
    return free[0] if free else None
