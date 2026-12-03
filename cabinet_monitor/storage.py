"""Store readings in a SQLite database file and load them back."""

import sqlite3
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path

from cabinet_monitor.reading import Reading

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS readings (
    timestamp   TEXT NOT NULL,
    location    TEXT NOT NULL,
    temperature REAL,
    humidity    REAL,
    PRIMARY KEY (timestamp, location)
);
"""


def open_db(path: Path | str) -> sqlite3.Connection:
    """Open (or create) the database at `path` and make sure the table exists."""
    db = sqlite3.connect(path)
    db.execute(CREATE_TABLE)
    return db


def save(db: sqlite3.Connection, batch: list[Reading]) -> None:
    """Add every reading in `batch` to the database as one row each."""
    # `with db` commits if the block finishes and rolls back if it raises,
    # so a batch is saved completely or not at all. It does not close db.
    with db:
        for item in batch:
            db.execute(
                "INSERT OR IGNORE INTO readings (timestamp, location, temperature, humidity) VALUES (?, ?, ?, ?)",
                (_to_db_time(item.timestamp), item.location, item.temperature_c, item.humidity_pct),
            )


def load(db: sqlite3.Connection, start: datetime, end: datetime) -> list[Reading]:
    """Return readings from `start` (included) to `end` (excluded), oldest first."""
    rows = db.execute(
        "SELECT timestamp, location, temperature, humidity FROM readings "
        "WHERE timestamp >= ? AND timestamp < ? "
        "ORDER BY timestamp",
        (_to_db_time(start), _to_db_time(end)),
    )
    return _to_readings(rows)


def load_all(db: sqlite3.Connection) -> list[Reading]:
    """Return every reading in the database, oldest first."""
    rows = db.execute(
        "SELECT timestamp, location, temperature, humidity FROM readings "
        "ORDER BY timestamp"
    )
    return _to_readings(rows)


def _to_readings(rows: Iterable[tuple[str, str, float | None, float | None]]) -> list[Reading]:
    """Turn database rows (timestamp, location, temperature, humidity) into Readings."""
    result = []
    for timestamp, location, temperature, humidity in rows:
        result.append(Reading(
            timestamp=datetime.fromisoformat(timestamp),
            location=location,
            temperature_c=temperature,
            humidity_pct=humidity,
        ))
    return result


def _to_db_time(moment: datetime) -> str:
    """Convert an aware datetime to the UTC ISO text stored in the database."""
    # Stored times are compared as text, which is only correct if all are UTC.
    if moment.tzinfo is None:
        raise ValueError(f"datetime must be timezone-aware, got {moment!r}")
    return moment.astimezone(UTC).isoformat()
