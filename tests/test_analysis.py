"""Tests for picking out recent readings, using fake readings."""

from datetime import datetime, timedelta, timezone

from cabinet_monitor.analysis import last_hours
from cabinet_monitor.reading import Reading

START = datetime(2000, 1, 1, tzinfo=timezone.utc)


def at_hour(hour: int) -> Reading:
    """Return a fake reading taken `hour` hours after START."""
    return Reading(START + timedelta(hours=hour), "Test", 10.0, 20.0)


def hours_of(readings: list[Reading]) -> list[int]:
    """Return each reading's time as whole hours after START, for easy comparing."""
    return [int((reading.timestamp - START) / timedelta(hours=1)) for reading in readings]


def test_empty_list_gives_empty_list() -> None:
    assert last_hours([], 3) == []


def test_keeps_only_the_last_hours() -> None:
    readings = [at_hour(hour) for hour in range(10)]  # hours 0..9, newest is 9
    assert hours_of(last_hours(readings, 3)) == [7, 8, 9]


def test_reading_exactly_at_window_start_is_left_out() -> None:
    readings = [at_hour(6), at_hour(9)]  # 6 is exactly 3 h before the newest
    assert hours_of(last_hours(readings, 3)) == [9]


def test_window_counts_from_newest_reading_not_the_clock() -> None:
    old_readings = [at_hour(hour) for hour in range(5)]  # all from the year 2000
    assert hours_of(last_hours(old_readings, 2)) == [3, 4]


def test_unsorted_input_keeps_its_order() -> None:
    readings = [at_hour(9), at_hour(2), at_hour(8)]
    assert hours_of(last_hours(readings, 3)) == [9, 8]


def test_window_longer_than_data_keeps_everything() -> None:
    readings = [at_hour(hour) for hour in range(4)]
    assert hours_of(last_hours(readings, 24)) == [0, 1, 2, 3]
