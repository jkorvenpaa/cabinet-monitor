"""Read from any data source and save the result to storage."""

import sqlite3

from cabinet_monitor.reading import Reading
from cabinet_monitor.sources.base import Source
from cabinet_monitor.storage import save


def collect(source: Source, db: sqlite3.Connection) -> list[Reading]:
    """Read readings from `source`, save them to `db`, and return them."""
    readings = source.read()
    save(db, readings)
    return readings
