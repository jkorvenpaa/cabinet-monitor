"""Store readings in a SQLite database file and load them back."""

import sqlite3
from datetime import datetime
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
    conn = sqlite3.connect(path)
    conn.execute(CREATE_TABLE)
    return conn


def save(conn: sqlite3.Connection, batch: list[Reading]) -> None:
    """Add every reading in `batch` to the database as one row each."""
    for item in batch:
        conn.execute(
            "INSERT OR IGNORE INTO readings (timestamp, location, temperature, humidity) VALUES (?, ?, ?, ?)",
            (item.timestamp.isoformat(), item.location, item.temperature_c, item.humidity_pct),
        )
    conn.commit()


def load(conn: sqlite3.Connection, start: datetime, end: datetime) -> list[Reading]:
    """Return readings from `start` (included) to `end` (excluded), oldest first."""
    rows = conn.execute(
        "SELECT timestamp, location, temperature, humidity FROM readings "
        "WHERE timestamp >= ? AND timestamp < ? "
        "ORDER BY timestamp",
        (start.isoformat(), end.isoformat()),
    )
    result = []
    for timestamp, location, temperature, humidity in rows:
        result.append(Reading(
            timestamp=datetime.fromisoformat(timestamp),
            location=location,
            temperature_c=temperature,
            humidity_pct=humidity,
        ))
    return result
