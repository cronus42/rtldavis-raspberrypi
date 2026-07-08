from datetime import UTC, datetime

import pytest

from weatherbridge.weather_state import WeatherState

NOW = datetime(2026, 7, 6, 12, 0, 0, tzinfo=UTC)


def davis_payload(**overrides: dict) -> dict:
    payload = {
        "temperature": {"value": 72.5, "received_at": NOW.isoformat(), "raw_message": "aa"},
        "wind": {"speed": 5, "direction": 180, "received_at": NOW.isoformat(), "raw_message": "bb"},
        "humidity": {"value": 55.0, "received_at": NOW.isoformat(), "raw_message": "cc"},
        "rain_rate": {"inches_per_hour": 0.0, "received_at": NOW.isoformat(), "raw_message": "dd"},
        "rainfall": {"total_clicks": 10, "received_at": NOW.isoformat(), "raw_message": "ee"},
    }
    payload.update(overrides)
    return payload


def test_has_min_data_false_until_both_sensors_report() -> None:
    state = WeatherState(station_elevation_m=250.0, station_id="KEXAMPLE1")
    assert not state.has_min_data()
    state.update_from_davis(davis_payload())
    assert not state.has_min_data()
    state.update_from_bme280(pressure_hpa=1000.0, temp_c=22.0)
    assert state.has_min_data()


def test_build_submitwx_params_includes_expected_fields() -> None:
    state = WeatherState(station_elevation_m=250.0, station_id="KEXAMPLE1")
    state.update_from_davis(davis_payload())
    state.update_from_bme280(pressure_hpa=1000.0, temp_c=22.0)

    params = state.build_submitwx_params(api_key="secret", now=NOW)

    assert params["ID"] == "KEXAMPLE1"
    assert params["PASSWORD"] == "secret"
    assert params["action"] == "updateraw"
    assert params["tempf"] == "72.5"
    assert params["humidity"] == "55"
    assert params["winddir"] == "180"
    assert params["windspeedmph"] == "5.0"
    assert "dewptf" in params
    assert "baromin" in params
    assert "rainin" in params
    assert "dailyrainin" in params


def test_rain_fields_reflect_accumulated_clicks() -> None:
    state = WeatherState(station_elevation_m=250.0, station_id="KEXAMPLE1")
    state.update_from_davis(davis_payload())
    state.update_from_bme280(pressure_hpa=1000.0, temp_c=22.0)
    # second observation, 3 more clicks
    later_payload = davis_payload()
    later_payload["rainfall"] = {
        "total_clicks": 13,
        "received_at": NOW.isoformat(),
        "raw_message": "ee",
    }
    state.update_from_davis(later_payload)

    params = state.build_submitwx_params(api_key="secret", now=NOW)
    assert params["rainin"] == "0.03"
    assert params["dailyrainin"] == "0.03"


def test_baromin_uses_isa_fallback_temp_when_no_sensor_temps_available() -> None:
    state = WeatherState(station_elevation_m=0.0, station_id="KEXAMPLE1")
    state.update_from_bme280(pressure_hpa=1000.0, temp_c=None)  # type: ignore[arg-type]
    # No Davis temp either; baromin should still compute using the ISA fallback.
    params = state.build_submitwx_params(api_key="secret", now=NOW)
    assert "baromin" in params
    assert float(params["baromin"]) == pytest.approx(1000.0 * 0.0295299830714, rel=1e-6)


def test_build_submitwx_params_station_id_override() -> None:
    state = WeatherState(station_elevation_m=250.0, station_id="KEXAMPLE1")
    state.update_from_davis(davis_payload())
    state.update_from_bme280(pressure_hpa=1000.0, temp_c=22.0)

    default_params = state.build_submitwx_params(api_key="secret", now=NOW)
    assert default_params["ID"] == "KEXAMPLE1"

    override_params = state.build_submitwx_params(
        api_key="wu-secret", now=NOW, station_id="KEXAMPLE2"
    )
    assert override_params["ID"] == "KEXAMPLE2"
    assert override_params["PASSWORD"] == "wu-secret"
