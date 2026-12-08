"""Compare readings to the plant limits and report their status."""

from dataclasses import dataclass
from enum import Enum

from cabinet_monitor.reading import Reading

type Zone = tuple[float, float]  # (low, high), both ends inclusive


class Status(Enum):
    """How a value compares to the optimal and okay limits."""

    OPTIMAL = "optimal"
    OK_HIGH = "ok high"
    OK_LOW = "ok low"
    BAD_HIGH = "bad high"
    BAD_LOW = "bad low"
    NO_DATA = "sensor not reporting"


@dataclass(frozen=True)
class Limits:
    """The optimal and okay zones for one measurement."""

    optimal: Zone
    ok: Zone

    def __post_init__(self) -> None:
        """Reject empty zones and an optimal zone that sticks out of the ok zone."""
        for name, (low, high) in (("optimal", self.optimal), ("ok", self.ok)):
            if low > high:
                raise ValueError(f"{name} low {low} is above high {high}")
        if not (self.ok[0] <= self.optimal[0] and self.optimal[1] <= self.ok[1]):
            raise ValueError(f"optimal {self.optimal} must lie inside ok {self.ok}")


def adjust_limits(limits: Limits, offset: float) -> Limits:
    """Shrink both zones by the sensor tolerance on both ends."""
    return Limits(
        optimal=(limits.optimal[0] + offset, limits.optimal[1] - offset),
        ok=(limits.ok[0] + offset, limits.ok[1] - offset),
    )


def check_value(value: float | None, limits: Limits) -> Status:
    """Return the status of `value` compared to the optimal and okay zones."""
    if value is None:
        return Status.NO_DATA
    optimal, ok = limits.optimal, limits.ok
    if optimal[0] <= value <= optimal[1]:
        return Status.OPTIMAL
    elif ok[0] <= value < optimal[0]:
        return Status.OK_LOW
    elif optimal[1] < value <= ok[1]:
        return Status.OK_HIGH
    elif value < ok[0]:
        return Status.BAD_LOW
    return Status.BAD_HIGH


def check_reading(reading: Reading, temperature: Limits,
                  humidity: Limits) -> tuple[Status, Status]:
    """Return the (temperature, humidity) status of one reading."""
    return (check_value(reading.temperature_c, temperature),
            check_value(reading.humidity_rh, humidity))
