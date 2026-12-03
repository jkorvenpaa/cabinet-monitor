# cabinet-monitor

A small Python tool for watching the climate in a plant cabinet (aroids,
target ~70–80 % relative humidity). It collects temperature and humidity
readings over time, stores them, charts them, and alerts when something
looks wrong.

## Status

Early development. Each run fetches the last hours of FMI readings,
saves them to a SQLite file, and prints everything stored so far.
Analysis, alerts and charts are not written yet.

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

Running again is safe: readings that are already stored are skipped.

## Tech

Python 3.13 with the standard library where possible, and pytest for tests.
