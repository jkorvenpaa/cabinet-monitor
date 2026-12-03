"""Tests for collecting readings from a source into storage, using a fake source."""

import sqlite3
from collections.abc import Iterator
from datetime import datetime, timezone

import pytest

from cabinet_monitor.collect import collect
from cabinet_monitor.reading import Reading
from cabinet_monitor.storage import load, open_db

DAY_START = datetime(2026, 12, 1, 0, tzinfo=timezone.utc)
DAY_END = datetime(2026, 12, 2, 0, tzinfo=timezone.utc)


def reading(hour: int) -> Reading:
    """Return a fake reading at `hour`:00 UTC on 1 December 2026."""
    return Reading(datetime(2026, 12, 1, hour, tzinfo=timezone.utc), "Fake", 21.0, 75.0)


class FakeSource:
    """A source that returns fixed readings instead of calling FMI or a sensor."""

    def __init__(self, readings: list[Reading]) -> None:
        """Remember the readings that read() will return."""
        self.readings = readings

    def read(self) -> list[Reading]:
        """Return the fixed readings."""
        return self.readings


@pytest.fixture
def db() -> Iterator[sqlite3.Connection]:
    """Give each test a fresh in-memory database and close it afterwards."""
    database = open_db(":memory:")
    yield database
    database.close()


def test_collect_returns_what_the_source_read(db: sqlite3.Connection) -> None:
    batch = [reading(10), reading(11)]
    assert collect(FakeSource(batch), db) == batch


def test_collect_saves_the_readings(db: sqlite3.Connection) -> None:
    batch = [reading(10), reading(11)]
    collect(FakeSource(batch), db)
    assert load(db, DAY_START, DAY_END) == batch


def test_collecting_overlapping_hours_twice_stores_each_once(db: sqlite3.Connection) -> None:
    collect(FakeSource([reading(10), reading(11)]), db)
    collect(FakeSource([reading(11), reading(12)]), db)
    assert load(db, DAY_START, DAY_END) == [reading(10), reading(11), reading(12)]
