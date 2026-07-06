import pytest

from weatherbridge.calculations import INHG_PER_HPA, dew_point_f, sea_level_pressure_inhg


def test_dew_point_equals_temp_at_100pct_humidity() -> None:
    assert dew_point_f(70.0, 100.0) == pytest.approx(70.0, abs=0.5)


def test_dew_point_below_temp_at_partial_humidity() -> None:
    assert dew_point_f(70.0, 50.0) < 70.0


def test_dew_point_lower_with_lower_humidity() -> None:
    dp_high = dew_point_f(70.0, 80.0)
    dp_low = dew_point_f(70.0, 30.0)
    assert dp_low < dp_high


def test_sea_level_pressure_unchanged_at_zero_elevation() -> None:
    result = sea_level_pressure_inhg(1000.0, 0.0, 15.0)
    assert result == pytest.approx(1000.0 * INHG_PER_HPA, rel=1e-9)


def test_sea_level_pressure_increases_with_elevation() -> None:
    at_sea_level = sea_level_pressure_inhg(1000.0, 0.0, 15.0)
    at_elevation = sea_level_pressure_inhg(1000.0, 250.0, 15.0)
    assert at_elevation > at_sea_level
