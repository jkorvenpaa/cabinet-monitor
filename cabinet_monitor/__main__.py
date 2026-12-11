"""Entry point: `python -m cabinet_monitor` fetches, saves, then prints all stored readings."""

import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from xml.etree.ElementTree import ParseError

from cabinet_monitor.collect import collect
from cabinet_monitor.config import ConfigError, load_config
from cabinet_monitor.display import format_readings
from cabinet_monitor.sources.fmi import FmiSource
from cabinet_monitor.storage import load_all, open_db

CONFIG_PATH = Path("config.toml")


def main() -> int:
    """Load config, fetch and save new readings, print the database; return exit code."""
    try:
        config = load_config(CONFIG_PATH)
        source = FmiSource(config.fmisid, config.fetch_hours)
        # closing() calls db.close() when the block ends, even after an error.
        with closing(open_db(config.db_path)) as db:
            collect(source, db)
            readings = load_all(db)
    except ConfigError as error:
        print(f"Config error: {error}", file=sys.stderr)
        return 1
    except sqlite3.Error as error:
        print(f"Could not save data: {error}", file=sys.stderr)
        return 1
    except (OSError, ParseError, ValueError) as error:
        print(f"Could not read data: {error}", file=sys.stderr)
        return 1
    print(format_readings(readings, config.timezone))
    return 0


if __name__ == "__main__":
    sys.exit(main())
