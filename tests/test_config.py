"""Tests for loading config.toml, using temporary files."""

from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from cabinet_monitor.alerts import Limits
from cabinet_monitor.config import Config, ConfigError, load_config

VALID = """
[fmi]
fmisid = 101004
hours = 24

[analysis]
hours = 12

[display]
timezone = "Europe/Helsinki"

[storage]
path = "cabinet.db"

[alerts.temperature]
optimal = [20.0, 30.0]
ok = [10.0, 40.0]
offset = 0.5

[alerts.humidity]
optimal = [75.0, 85.0]
ok = [70.0, 90.0]
offset = 2.0
"""


def write(tmp_path: Path, text: str) -> Path:
    """Write text to a config file in a temporary directory, return its path."""
    path = tmp_path / "config.toml"
    path.write_text(text)
    return path


def test_valid_config_is_loaded(tmp_path: Path) -> None:
    config = load_config(write(tmp_path, VALID))
    assert config == Config(
        fmisid=101004,
        fetch_hours=24,
        summary_hours=12,
        timezone=ZoneInfo("Europe/Helsinki"),
        db_path=Path("cabinet.db"),
        temperature=Limits(optimal=(20.5, 29.5), ok=(10.5, 39.5)),
        humidity=Limits(optimal=(77.0, 83.0), ok=(72.0, 88.0)),
    )


def test_missing_key_names_the_key(tmp_path: Path) -> None:
    path = write(tmp_path, VALID.replace("hours = 24", ""))
    with pytest.raises(ConfigError, match="fmi.hours"):
        load_config(path)


def test_missing_section_names_the_key(tmp_path: Path) -> None:
    path = write(tmp_path, VALID.replace('[display]\ntimezone = "Europe/Helsinki"\n', ""))
    with pytest.raises(ConfigError, match="display.timezone"):
        load_config(path)


def test_wrong_type_is_rejected(tmp_path: Path) -> None:
    path = write(tmp_path, VALID.replace("101004", '"Kumpula"'))
    with pytest.raises(ConfigError, match="fmi.fmisid"):
        load_config(path)


def test_boolean_is_not_accepted_as_number(tmp_path: Path) -> None:
    path = write(tmp_path, VALID.replace("hours = 24", "hours = true"))
    with pytest.raises(ConfigError, match="fmi.hours"):
        load_config(path)


def test_hours_must_be_positive(tmp_path: Path) -> None:
    path = write(tmp_path, VALID.replace("hours = 24", "hours = 0"))
    with pytest.raises(ConfigError, match="fmi.hours"):
        load_config(path)


def test_missing_summary_hours_is_rejected(tmp_path: Path) -> None:
    path = write(tmp_path, VALID.replace("hours = 12", ""))
    with pytest.raises(ConfigError, match="analysis.hours"):
        load_config(path)


def test_summary_hours_must_be_positive(tmp_path: Path) -> None:
    path = write(tmp_path, VALID.replace("hours = 12", "hours = 0"))
    with pytest.raises(ConfigError, match="analysis.hours"):
        load_config(path)


def test_unknown_timezone_is_rejected(tmp_path: Path) -> None:
    path = write(tmp_path, VALID.replace("Europe/Helsinki", "Europe/Kumpula"))
    with pytest.raises(ConfigError, match="Europe/Kumpula"):
        load_config(path)


def test_invalid_toml_is_reported(tmp_path: Path) -> None:
    path = write(tmp_path, "[fmi\nfmisid = ")
    with pytest.raises(ConfigError):
        load_config(path)


def test_missing_storage_path_is_rejected(tmp_path: Path) -> None:
    path = write(tmp_path, VALID.replace('path = "cabinet.db"', ""))
    with pytest.raises(ConfigError, match="storage.path"):
        load_config(path)


def test_empty_storage_path_is_rejected(tmp_path: Path) -> None:
    path = write(tmp_path, VALID.replace('"cabinet.db"', '""'))
    with pytest.raises(ConfigError, match="storage.path"):
        load_config(path)


def test_missing_alert_setting_is_rejected(tmp_path: Path) -> None:
    path = write(tmp_path, VALID.replace("optimal = [75.0, 85.0]", ""))
    with pytest.raises(ConfigError, match="alerts.humidity.optimal"):
        load_config(path)


def test_zone_must_have_two_numbers(tmp_path: Path) -> None:
    path = write(tmp_path, VALID.replace("ok = [10.0, 40.0]", "ok = [10.0]"))
    with pytest.raises(ConfigError, match="alerts.temperature.ok"):
        load_config(path)


def test_offset_must_be_a_number(tmp_path: Path) -> None:
    path = write(tmp_path, VALID.replace("offset = 0.5", 'offset = "x"'))
    with pytest.raises(ConfigError, match="alerts.temperature.offset"):
        load_config(path)


def test_offset_must_not_be_negative(tmp_path: Path) -> None:
    path = write(tmp_path, VALID.replace("offset = 0.5", "offset = -0.5"))
    with pytest.raises(ConfigError, match="alerts.temperature.offset"):
        load_config(path)


def test_offset_too_big_for_zone_is_rejected(tmp_path: Path) -> None:
    path = write(tmp_path, VALID.replace("offset = 0.5", "offset = 6.0"))
    with pytest.raises(ConfigError, match="alerts.temperature"):
        load_config(path)


def test_whole_numbers_are_accepted_in_zones(tmp_path: Path) -> None:
    path = write(tmp_path, VALID.replace("[20.0, 30.0]", "[20, 30]"))
    assert load_config(path).temperature.optimal == (20.5, 29.5)
