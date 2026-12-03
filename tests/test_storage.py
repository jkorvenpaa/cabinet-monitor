"""Tests for saving readings to SQLite and loading them back, using fake readings."""

import sqlite3
from collections.abc import Iterator
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from cabinet_monitor.reading import Reading
from cabinet_monitor.storage import load, load_all, open_db, save

DAY_START = datetime(2026, 12, 1, 0, tzinfo=timezone.utc)
DAY_END = datetime(2026, 12, 2, 0, tzinfo=timezone.utc)
HELSINKI = ZoneInfo("Europe/Helsinki")  # UTC+2 in December


def at(hour: int) -> datetime:
    """Return 1 December 2026 at `hour`:00 UTC."""
    return datetime(2026, 12, 1, hour, tzinfo=timezone.utc)


def reading(
    hour: int,
    temp: float | None = 21.4,
    hum: float | None = 72.0,
    location: str = "Test Station",
) -> Reading:
    """Return a fake reading at `hour`:00 UTC on 1 December 2026."""
    return Reading(at(hour), location, temp, hum)


@pytest.fixture
def db() -> Iterator[sqlite3.Connection]:
    """Give each test a fresh in-memory database and close it afterwards."""
    database = open_db(":memory:")
    yield database
    database.close()


def test_saved_readings_load_back_unchanged(db: sqlite3.Connection) -> None:
    batch = [reading(10), reading(11, temp=22.5, hum=75.5)]
    save(db, batch)
    assert load(db, DAY_START, DAY_END) == batch


def test_missing_values_load_back_as_none(db: sqlite3.Connection) -> None:
    batch = [reading(10, temp=None), reading(11, hum=None)]
    save(db, batch)
    assert load(db, DAY_START, DAY_END) == batch


def test_readings_load_oldest_first(db: sqlite3.Connection) -> None:
    save(db, [reading(12), reading(10), reading(11)])
    hours = [r.timestamp.hour for r in load(db, DAY_START, DAY_END)]
    assert hours == [10, 11, 12]


def test_start_is_included_and_end_is_excluded(db: sqlite3.Connection) -> None:
    save(db, [reading(10), reading(11), reading(12)])
    hours = [r.timestamp.hour for r in load(db, at(10), at(12))]
    assert hours == [10, 11]


def test_readings_outside_range_are_not_loaded(db: sqlite3.Connection) -> None:
    save(db, [reading(8), reading(10), reading(14)])
    hours = [r.timestamp.hour for r in load(db, at(9), at(12))]
    assert hours == [10]


def test_load_returns_empty_list_when_nothing_matches(db: sqlite3.Connection) -> None:
    save(db, [reading(10)])
    assert load(db, at(12), at(14)) == []


def test_duplicate_is_skipped_and_first_value_kept(db: sqlite3.Connection) -> None:
    save(db, [reading(10, temp=21.0)])
    save(db, [reading(10, temp=99.0)])
    assert load(db, DAY_START, DAY_END) == [reading(10, temp=21.0)]


def test_same_time_at_two_locations_keeps_both(db: sqlite3.Connection) -> None:
    batch = [reading(10, location="Cabinet"), reading(10, location="Kumpula")]
    save(db, batch)
    assert len(load(db, DAY_START, DAY_END)) == 2


def test_saved_readings_survive_reopening(tmp_path: Path) -> None:
    db_file = tmp_path / "test.db"
    first = open_db(db_file)
    save(first, [reading(10)])
    first.close()

    second = open_db(db_file)
    try:
        assert load(second, DAY_START, DAY_END) == [reading(10)]
    finally:
        second.close()


def test_load_rejects_naive_datetime(db: sqlite3.Connection) -> None:
    naive = datetime(2026, 12, 1, 10)
    with pytest.raises(ValueError):
        load(db, naive, DAY_END)


def test_load_accepts_window_in_other_timezone(db: sqlite3.Connection) -> None:
    save(db, [reading(10)])
    start = datetime(2026, 12, 1, 11, 30, tzinfo=HELSINKI)  # 09:30 UTC
    end = datetime(2026, 12, 1, 12, 30, tzinfo=HELSINKI)    # 10:30 UTC
    assert load(db, start, end) == [reading(10)]


def test_save_stores_other_timezone_as_utc(db: sqlite3.Connection) -> None:
    local_noon = datetime(2026, 12, 1, 12, tzinfo=HELSINKI)  # 10:00 UTC
    save(db, [Reading(local_noon, "Test Station", 21.4, 72.0)])
    loaded = load(db, at(9), at(11))
    assert [r.timestamp.hour for r in loaded] == [10]
    assert loaded[0].timestamp.utcoffset() == timedelta(0)


def test_save_rejects_naive_datetime(db: sqlite3.Connection) -> None:
    naive = Reading(datetime(2026, 12, 1, 10), "Test Station", 21.4, 72.0)
    with pytest.raises(ValueError):
        save(db, [naive])


def test_failed_save_leaves_no_partial_batch(db: sqlite3.Connection) -> None:
    naive = Reading(datetime(2026, 12, 1, 11), "Test Station", 21.4, 72.0)
    with pytest.raises(ValueError):
        save(db, [reading(10), naive])
    save(db, [reading(12)])  # a later commit must not write reading(10)
    assert load(db, DAY_START, DAY_END) == [reading(12)]


def test_load_all_returns_every_row_oldest_first(db: sqlite3.Connection) -> None:
    next_day = Reading(datetime(2026, 12, 2, 9, tzinfo=timezone.utc), "Test Station", 20.0, 70.0)
    save(db, [next_day, reading(10, location="Cabinet"), reading(8, location="Kumpula")])
    assert load_all(db) == [
        reading(8, location="Kumpula"),
        reading(10, location="Cabinet"),
        next_day,
    ]


def test_load_all_on_empty_database_returns_empty_list(db: sqlite3.Connection) -> None:
    assert load_all(db) == []
