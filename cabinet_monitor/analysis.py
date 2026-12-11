"""Pick out and summarize recent readings. Knows nothing about FMI or the database."""

from dataclasses import dataclass
from datetime import timedelta

from cabinet_monitor.alerts import Limits, Status, check_value
from cabinet_monitor.reading import Reading


def last_hours(readings: list[Reading], hours: int) -> list[Reading]:
    """Return the readings from the `hours` hours that end at the newest reading."""
    if not readings:
        return []
    newest = max(reading.timestamp for reading in readings)
    window_start = newest - timedelta(hours=hours)
    return [reading for reading in readings if reading.timestamp > window_start]


@dataclass(frozen=True)
class Summary:
    """Results for one measurement over the summary hours."""

    statuses: list[Status]  # one per hour, oldest first
    minimum: float | None  # None if every hour is missing
    average: float | None
    maximum: float | None
    optimal_share: float | None  # optimal hours / hours with data


def summarize(readings: list[Reading], hours: int,
              temperature: Limits, humidity: Limits) -> tuple[Summary, Summary]:
    """Return the (temperature, humidity) summary of the last `hours` hours."""
    # call last_hours()
    # find the newest hour (round the newest timestamp down to the hour)
    # build a list of `hours` temperature values, oldest first, None where no reading
    # same for humidity
    # return (_summarize_values(temps, temperature), _summarize_values(hums, humidity))
    raise NotImplementedError


def _summarize_values(values: list[float | None], limits: Limits) -> Summary:
    """Build one Summary from hourly values."""
    # statuses: check_value() on every value
    # present: the values that are not None
    # min / average / max of present, or None if present is empty
    # optimal_share: count of OPTIMAL statuses / len(present)
    raise NotImplementedError
