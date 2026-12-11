# Project: cabinet-monitor

A small Python tool that collects temperature and humidity readings over time,
stores them, charts them, and shows when something looks wrong.
It is for a plant cabinet (aroids; optimal 23–26 °C and 75–85 % RH, see
`config.toml`). Until the sensor hardware is connected, it reads hourly data
from the Finnish Meteorological Institute (FMI) open data API.

Project status, next steps and past decisions are in `TODO.md`. Read it first.

## Workflow

1. Before coding a feature, check the existing design and raise problems first.
2. Propose a short plan (max ~5 lines, one sentence per function) and write
   it into `TODO.md`. Wait for approval.
3. Work in small steps: one function or fix at a time.
4. After each change, explain in a few sentences what changed and why,
   run the tests and show the result.
5. Keep `TODO.md` up to date.

- Don't add new dependencies without asking first.

## Architecture rules

- The data source must be swappable. All sources (FMI now, a real sensor
  later) implement the same small interface, `read() -> list[Reading]`.
  Nothing outside the source module should know where data comes from.
- Keep the layers separate: data source, storage (SQLite), analysis/alerts,
  display/charts. Analysis and alert logic must not depend on FMI or on the
  database.
- Configuration (station, thresholds, intervals) lives in `config.toml`,
  not in the code.

## Code and tests

- Python 3.13, standard library first. Use a virtual environment (`.venv`).
- Type hints on all functions. Short, clear names. Small functions.
- Write the code first, then its tests. Do not use test-first (TDD).
- Every module gets pytest tests with fake data. Tests must not call the
  real FMI API.
- One-line docstring on every public function and test helper.
  `test_*` functions get no docstring; the name is enough.
- In tests, use clearly fake values (like 10/20/30/40), not copies of the
  real config values.

## Commands

- Set up: `python3.13 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
- Run the program: `python -m cabinet_monitor`
- Run tests: `pytest`
