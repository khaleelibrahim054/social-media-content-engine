from datetime import UTC, datetime, time

from reels.domain.slots import SlotSpec, free_slots, next_free_slot, occurrences

MWF = [SlotSpec(0, time(19, 30)), SlotSpec(2, time(19, 30)), SlotSpec(4, time(19, 30))]
IST = "Asia/Kolkata"


def utc(*args: int) -> datetime:
    return datetime(*args, tzinfo=UTC)


def test_slots_are_in_the_pages_timezone() -> None:
    # Monday 2026-01-05 12:00 UTC; 19:30 IST is 14:00 UTC
    assert next_free_slot(MWF, IST, utc(2026, 1, 5, 12), [], 14) == utc(2026, 1, 5, 14, 0)


def test_a_slot_that_already_passed_today_moves_to_the_next_slot_day() -> None:
    assert next_free_slot(MWF, IST, utc(2026, 1, 5, 15), [], 14) == utc(2026, 1, 7, 14, 0)


def test_the_week_wraps_from_friday_to_monday() -> None:
    assert next_free_slot(MWF, IST, utc(2026, 1, 9, 15), [], 14) == utc(2026, 1, 12, 14, 0)


def test_taken_slots_are_skipped() -> None:
    taken = [utc(2026, 1, 5, 14, 0), utc(2026, 1, 7, 14, 0)]
    assert next_free_slot(MWF, IST, utc(2026, 1, 5, 12), taken, 14) == utc(2026, 1, 9, 14, 0)


def test_a_timezone_ahead_of_utc_changes_the_weekday_in_utc_terms() -> None:
    # Pacific/Auckland (UTC+13 in January): Monday 08:00 local is Sunday 19:00 UTC
    slots = [SlotSpec(0, time(8, 0))]
    assert next_free_slot(slots, "Pacific/Auckland", utc(2026, 1, 4, 12), [], 14) == utc(2026, 1, 4, 19, 0)


def test_after_is_judged_in_local_time_not_utc() -> None:
    # 2026-01-05 20:00 UTC is already Tuesday 01:30 IST, so Monday's slot is behind us
    assert next_free_slot(MWF, IST, utc(2026, 1, 5, 20), [], 14) == utc(2026, 1, 7, 14, 0)


def test_no_active_slots_means_no_slot() -> None:
    assert next_free_slot([], IST, utc(2026, 1, 5), [], 28) is None


def test_the_search_stops_at_the_horizon() -> None:
    taken = [utc(2026, 1, 5, 14), utc(2026, 1, 7, 14), utc(2026, 1, 9, 14)]
    assert next_free_slot(MWF, IST, utc(2026, 1, 5, 12), taken, 3) is None


def test_free_slots_lists_every_free_slot_in_the_horizon_in_order() -> None:
    found = free_slots(MWF, IST, utc(2026, 1, 5, 12), 7, [utc(2026, 1, 7, 14)])
    assert found == [utc(2026, 1, 5, 14), utc(2026, 1, 9, 14), utc(2026, 1, 12, 14)]


def test_two_slots_on_one_day_are_both_returned() -> None:
    slots = [SlotSpec(0, time(9, 0)), SlotSpec(0, time(19, 30))]
    got = list(occurrences(slots, IST, utc(2026, 1, 4, 0), 1))
    assert got == [utc(2026, 1, 5, 3, 30), utc(2026, 1, 5, 14, 0)]
