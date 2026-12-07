"""Compare readings to the plant limits and report their status."""

from enum import Enum


class Status(Enum):
    """How a value compares to the optimal and okay limits."""

    OPTIMAL = "optimal"
    OK_HIGH = "ok high"
    OK_LOW = "ok low"
    BAD_HIGH = "bad high"
    BAD_LOW = "bad low"

def adjust_limits(limits: tuple[float, float], offset: float) -> tuple[float, float]:
    """Shrink the limits by the sensor tolerance on both ends."""
    return (limits[0] + offset, limits[1] - offset)


def check_value(value: float, optimal: tuple[float, float],
                ok: tuple[float, float]) -> Status:
    """Return the status of `value` compared to the optimal and okay limits."""
    if optimal[0] <= value <= optimal[1]:
        return Status.OPTIMAL
    elif optimal[0] >= value >= ok[0]:
        return Status.OK_LOW
    elif optimal[1] <= value <= ok[1]:
        return Status.OK_HIGH
    elif value < ok[0]:
        return Status.BAD_LOW
    return Status.BAD_HIGH
