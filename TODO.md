# TODO

## Done
- FMI data source (`sources/fmi.py`) behind the `Source` interface
- SQLite storage; running again skips stored readings
- Config file (`config.toml`) with station, timezone, database and limits
- Alert logic (`alerts.py`): `check_value`, `check_reading`, missing value → NO_DATA
- Table of all readings printed by `python -m cabinet_monitor`

## Next: 24-hour summary  (plan approved)
Printed above the table, one block per hour, oldest on the left:

    Temperature  ████████████████████░░░X   83 % optimal   22.8 / 24.6 / 26.3 °C

█ optimal, ░ ok, X bad, · no data (green/yellow/red when in a terminal)

Plan:
1. [done] `config.toml`: `[analysis] hours = 24`. `Config.hours` renamed to
   `fetch_hours`, new `summary_hours`.
2. `analysis.py`: tests with fake readings.
   - [done] `last_hours()` picks the last 24 h (counted from the newest reading)
   - `summarize()` returns a `Summary` (hour statuses, min/avg/max, % optimal)
   - % optimal counts only hours with data
   - min/avg/max skip missing values; "–" if all are missing
3. `display.py`: `format_bar()` and `format_summary()` turn a `Summary` into text.
4. `__main__.py`: print the summary above the table.

## Later
- Charts (may need a new dependency, ask first)
- Update README (still says alerts are "in progress")
- Real sensor (Sensirion SHT40, read once an hour), when it arrives:
  - a new `Source` next to `fmi.py`
  - split `__main__.py` into two commands: `collect` (run every hour by
    cron or a systemd timer) and `show` (run by hand). The sensor only
    measures "now", so collecting must be scheduled.

## Decisions
- I run the program by hand. No notifications, no saved-alerts table.
  (Changes when the sensor arrives: collecting becomes scheduled.)