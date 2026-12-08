# cabinet-monitor

A small Python tool for watching the climate in a plant cabinet (aroids).
It collects temperature and humidity readings over time, stores them,
charts them, and alerts when something looks wrong. The limits in
`config.toml` are the ones intended for the final cabinet: optimal
23–26 °C and 75–85 % relative humidity.

Until the sensor hardware is connected, readings come from the Finnish
Meteorological Institute (FMI) open data API instead. The data source is
swappable, so the sensor can replace FMI without changes elsewhere.

## Status

Early development. Each run fetches the last hours of FMI readings,
saves them to a SQLite file, and prints everything stored so far.

Alerts are in progress: the plant limits are loaded from the config and
a single value can be sorted into a zone (optimal, ok or bad, low or
high), but readings are not checked yet. Analysis and charts are not
written yet.

## Usage

```sh
python3.13 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
python -m cabinet_monitor   # fetch, save and print readings
pytest                      # run the tests
```

Settings are in `config.toml`:

- `[fmi]` – station (`fmisid`) and how many past `hours` one run fetches
- `[display]` – timezone used when printing (stored data is always UTC)
- `[storage]` – path of the SQLite database file
- `[alerts.temperature]`, `[alerts.humidity]` – the plant's `optimal` and
  `ok` zones as `[low, high]`, and the sensor's maximum error (`offset`).
  Both zones are shrunk by the offset on each end, so an alert comes
  before the real limit is crossed.

Running again is safe: readings that are already stored are skipped.

## Tech

Python 3.13 with the standard library where possible, and pytest for tests.
Readings are stored in SQLite through Python's built-in `sqlite3` module.

## Development

A learning project for Python, SQLite and agentic coding with
[Claude Code](https://claude.com/claude-code). Some features I wrote
myself; others Claude wrote and I reviewed.
