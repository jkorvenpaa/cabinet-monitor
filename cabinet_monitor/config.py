"""Load settings from config.toml into a validated Config object."""

import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from cabinet_monitor.alerts import Limits, Zone, adjust_limits


class ConfigError(ValueError):
    """Raised when the config file is missing, malformed or has bad values."""


@dataclass(frozen=True)
class Config:
    """All settings the program needs."""

    fmisid: int
    fetch_hours: int  # how many past hours one FMI fetch covers
    summary_hours: int  # how many hours the summary shows
    timezone: ZoneInfo
    db_path: Path
    temperature: Limits  # already shrunk by the sensor offset
    humidity: Limits  # already shrunk by the sensor offset

    def __post_init__(self) -> None:
        """Reject hour settings below 1."""
        for setting, value in (("fmi.hours", self.fetch_hours),
                               ("analysis.hours", self.summary_hours)):
            if value < 1:
                raise ConfigError(f"{setting} must be at least 1, got {value}")


def load_config(path: Path) -> Config:
    """Read and validate the config file at `path`."""
    data = _read_toml(path)
    db_path = _get(data, "storage", "path", str)
    if not db_path.strip():
        raise ConfigError("storage.path must not be empty")
    return Config(
        fmisid=_get(data, "fmi", "fmisid", int),
        fetch_hours=_get(data, "fmi", "hours", int),
        summary_hours=_get(data, "analysis", "hours", int),
        timezone=_timezone(_get(data, "display", "timezone", str)),
        db_path=Path(db_path),
        temperature=_read_plant_limits(data, "temperature"),
        humidity=_read_plant_limits(data, "humidity"),
    )


def _read_toml(path: Path) -> dict[str, Any]:
    """Parse the TOML file, turning file and syntax errors into ConfigError."""
    try:
        with path.open("rb") as file:
            return tomllib.load(file)
    except OSError as error:
        raise ConfigError(f"cannot read {path}: {error}") from error
    except tomllib.TOMLDecodeError as error:
        raise ConfigError(f"invalid TOML in {path}: {error}") from error


def _get[T](data: dict[str, Any], section: str, key: str, kind: type[T]) -> T:
    """Return data[section][key], checking that it exists and has type `kind`."""
    name = f"{section}.{key}"
    table = data.get(section, {})
    value = table.get(key) if isinstance(table, dict) else None
    if value is None:
        raise ConfigError(f"missing setting {name}")
    # bool is a subclass of int in Python, so `true` would pass as 1 otherwise.
    if isinstance(value, bool) or not isinstance(value, kind):
        raise ConfigError(f"{name} must be {kind.__name__}, got {value!r}")
    return value


def _read_plant_limits(toml: dict[str, Any], measurement: str) -> Limits:
    """Read the plant's zones for `measurement` and shrink them by the sensor error."""
    optimal_zone = _read_zone(toml, measurement, "optimal")
    ok_zone = _read_zone(toml, measurement, "ok")
    sensor_error = _read_sensor_error(toml, measurement)
    try:
        return adjust_limits(Limits(optimal_zone, ok_zone), sensor_error)
    except ValueError as error:  # Limits rejected the zones
        raise ConfigError(f"alerts.{measurement}: {error}") from error


def _read_zone(toml: dict[str, Any], measurement: str, zone: str) -> Zone:
    """Read alerts.<measurement>.<zone>, e.g. alerts.humidity.ok = [70, 90]."""
    setting = f"alerts.{measurement}.{zone}"
    value = _alert_setting(toml, measurement, zone)
    if not isinstance(value, list) or len(value) != 2:
        raise ConfigError(f"{setting} must be [low, high], got {value!r}")
    return (_as_float(value[0], setting), _as_float(value[1], setting))


def _read_sensor_error(toml: dict[str, Any], measurement: str) -> float:
    """Read alerts.<measurement>.offset, the sensor's maximum error (0 or more)."""
    setting = f"alerts.{measurement}.offset"
    sensor_error = _as_float(_alert_setting(toml, measurement, "offset"), setting)
    if sensor_error < 0:
        raise ConfigError(f"{setting} must not be negative, got {sensor_error}")
    return sensor_error


def _alert_setting(toml: dict[str, Any], measurement: str, key: str) -> Any:
    """Return alerts.<measurement>.<key>, raising ConfigError if it is missing."""
    alerts = toml.get("alerts", {})
    section = alerts.get(measurement, {}) if isinstance(alerts, dict) else {}
    value = section.get(key) if isinstance(section, dict) else None
    if value is None:
        raise ConfigError(f"missing setting alerts.{measurement}.{key}")
    return value


def _as_float(value: Any, setting: str) -> float:
    """Return a TOML int or float as a float, rejecting anything else."""
    # bool is a subclass of int in Python, so `true` would pass as 1 otherwise.
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigError(f"{setting} must be a number, got {value!r}")
    return float(value)


def _timezone(name: str) -> ZoneInfo:
    """Return the ZoneInfo for an IANA name like 'Europe/Helsinki'."""
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError) as error:
        raise ConfigError(f"unknown timezone {name!r}") from error
