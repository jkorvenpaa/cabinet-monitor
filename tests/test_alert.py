"""Tests for sorting values into zones and validating Limits, using fake limits."""

from datetime import datetime, timezone

import pytest

from cabinet_monitor.alerts import Limits, Status, adjust_limits, check_reading, check_value
from cabinet_monitor.reading import Reading

TESTLIMITS = Limits(optimal=(23.0, 26.0), ok=(21.0, 28.0))
HUMIDITY_TESTLIMITS = Limits(optimal=(75.0, 85.0), ok=(70.0, 90.0))


def reading(temp: float | None, hum: float | None) -> Reading:
    """Return a fake reading with the given temperature and humidity."""
    return Reading(datetime(2026, 12, 1, 12, tzinfo=timezone.utc), "Test", temp, hum)


def test_value_in_optimal_zone() -> None:
    assert check_value(24.5, TESTLIMITS) == Status.OPTIMAL
    assert check_value(23, TESTLIMITS) == Status.OPTIMAL
    assert check_value(26, TESTLIMITS) == Status.OPTIMAL


def test_value_in_ok_low_zone() -> None:
    assert check_value(22.1, TESTLIMITS) == Status.OK_LOW
    assert check_value(22.9, TESTLIMITS) == Status.OK_LOW
    assert check_value(21, TESTLIMITS) == Status.OK_LOW


def test_value_in_ok_high_zone() -> None:
    assert check_value(26.1, TESTLIMITS) == Status.OK_HIGH
    assert check_value(27, TESTLIMITS) == Status.OK_HIGH
    assert check_value(28, TESTLIMITS) == Status.OK_HIGH


def test_value_in_bad_low_zone() -> None:
    assert check_value(20.9, TESTLIMITS) == Status.BAD_LOW
    assert check_value(10, TESTLIMITS) == Status.BAD_LOW


def test_value_in_bad_high_zone() -> None:
    assert check_value(28.1, TESTLIMITS) == Status.BAD_HIGH
    assert check_value(40, TESTLIMITS) == Status.BAD_HIGH


def test_limits_reject_optimal_low_above_high() -> None:
    with pytest.raises(ValueError):
        Limits(optimal=(30.0, 20.0), ok=(10.0, 40.0))


def test_limits_reject_ok_low_above_high() -> None:
    with pytest.raises(ValueError):
        Limits(optimal=(10.0, 20.0), ok=(90.0, 40.0))


def test_limits_reject_optimal_outside_ok() -> None:
    with pytest.raises(ValueError):
        Limits(optimal=(20.0, 26.0), ok=(21.0, 28.0))


def test_zero_offset_keeps_limits() -> None:
    assert adjust_limits(TESTLIMITS, 0) == TESTLIMITS


def test_offset_shrinks_both_zones() -> None:
    adjusted = adjust_limits(TESTLIMITS, 0.4)
    assert adjusted.optimal == pytest.approx((23.4, 25.6))
    assert adjusted.ok == pytest.approx((21.4, 27.6))


def test_offset_too_big_is_rejected() -> None:
    with pytest.raises(ValueError):
        adjust_limits(TESTLIMITS, 2.0)


def test_missing_value_is_no_data() -> None:
    assert check_value(None, TESTLIMITS) == Status.NO_DATA


def test_reading_checks_each_value_against_its_own_limits() -> None:
    result = check_reading(reading(24.0, 95.0), TESTLIMITS, HUMIDITY_TESTLIMITS)
    assert result == (Status.OPTIMAL, Status.BAD_HIGH)


def test_reading_with_missing_humidity() -> None:
    result = check_reading(reading(24.0, None), TESTLIMITS, HUMIDITY_TESTLIMITS)
    assert result == (Status.OPTIMAL, Status.NO_DATA)


def test_reading_with_missing_temperature() -> None:
    result = check_reading(reading(None, 80.0), TESTLIMITS, HUMIDITY_TESTLIMITS)
    assert result == (Status.NO_DATA, Status.OPTIMAL)
