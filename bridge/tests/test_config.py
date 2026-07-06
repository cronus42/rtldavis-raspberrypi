import pytest

from weatherbridge.config import ConfigError, load_config

REQUIRED_ENV = {
    "PWS_STATION_ID": "KORNEWBE77",
    "PWS_API_KEY": "test-key",
    "STATION_ELEVATION_M": "289.6",
}


def test_loads_required_fields() -> None:
    config = load_config(REQUIRED_ENV)
    assert config.station_id == "KORNEWBE77"
    assert config.api_key == "test-key"
    assert config.station_elevation_m == pytest.approx(289.6)


def test_defaults_applied() -> None:
    config = load_config(REQUIRED_ENV)
    assert config.listen_host == "127.0.0.1"
    assert config.listen_port == 8081
    assert config.upload_interval_seconds == pytest.approx(60.0)
    assert config.bme280_i2c_address is None


def test_missing_required_field_raises() -> None:
    env = dict(REQUIRED_ENV)
    del env["PWS_API_KEY"]
    with pytest.raises(ConfigError):
        load_config(env)


def test_invalid_elevation_raises() -> None:
    env = dict(REQUIRED_ENV)
    env["STATION_ELEVATION_M"] = "not-a-number"
    with pytest.raises(ConfigError):
        load_config(env)


def test_bme280_address_parsed_as_hex() -> None:
    env = dict(REQUIRED_ENV)
    env["BME280_I2C_ADDRESS"] = "0x77"
    config = load_config(env)
    assert config.bme280_i2c_address == 0x77
