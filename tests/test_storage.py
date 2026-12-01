"""Tests for saving readings to SQLite and loading them back, using fake readings."""

import sqlite3
from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path

import pytest

from cabinet_monitor.reading import Reading
from cabinet_monitor.storage import load, open_db, save

DAY_START = datetime(2026, 12, 1, 0, tzinfo=timezone.utc)
DAY_END = datetime(2026, 12, 2, 0, tzinfo=timezone.utc)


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
def conn() -> Iterator[sqlite3.Connection]:
    """Give each test a fresh in-memory database and close it afterwards."""
    connection = open_db(":memory:")
    yield connection
    connection.close()


def test_saved_readings_load_back_unchanged(conn: sqlite3.Connection) -> None:
    batch = [reading(10), reading(11, temp=22.5, hum=75.5)]
    save(conn, batch)
    assert load(conn, DAY_START, DAY_END) == batch


def test_missing_values_load_back_as_none(conn: sqlite3.Connection) -> None:
    batch = [reading(10, temp=None), reading(11, hum=None)]
    save(conn, batch)
    assert load(conn, DAY_START, DAY_END) == batch


def test_readings_load_oldest_first(conn: sqlite3.Connection) -> None:
    save(conn, [reading(12), reading(10), reading(11)])
    hours = [r.timestamp.hour for r in load(conn, DAY_START, DAY_END)]
    assert hours == [10, 11, 12]


def test_start_is_included_and_end_is_excluded(conn: sqlite3.Connection) -> None:
    save(conn, [reading(10), reading(11), reading(12)])
    hours = [r.timestamp.hour for r in load(conn, at(10), at(12))]
    assert hours == [10, 11]


def test_readings_outside_range_are_not_loaded(conn: sqlite3.Connection) -> None:
    save(conn, [reading(8), reading(10), reading(14)])
    hours = [r.timestamp.hour for r in load(conn, at(9), at(12))]
    assert hours == [10]


def test_load_returns_empty_list_when_nothing_matches(conn: sqlite3.Connection) -> None:
    save(conn, [reading(10)])
    assert load(conn, at(12), at(14)) == []


def test_duplicate_is_skipped_and_first_value_kept(conn: sqlite3.Connection) -> None:
    save(conn, [reading(10, temp=21.0)])
    save(conn, [reading(10, temp=99.0)])
    assert load(conn, DAY_START, DAY_END) == [reading(10, temp=21.0)]


def test_same_time_at_two_locations_keeps_both(conn: sqlite3.Connection) -> None:
    batch = [reading(10, location="Cabinet"), reading(10, location="Kumpula")]
    save(conn, batch)
    assert len(load(conn, DAY_START, DAY_END)) == 2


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
