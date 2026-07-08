import pytest

from weatherbridge.config import ConfigError, load_config

REQUIRED_ENV = {
    "PWS_STATION_ID": "KEXAMPLE1",
    "PWS_API_KEY": "test-key",
    "STATION_ELEVATION_M": "250.0",
}


def test_loads_required_fields() -> None:
    config = load_config(REQUIRED_ENV)
    assert config.station_id == "KEXAMPLE1"
    assert config.api_key == "test-key"
    assert config.station_elevation_m == pytest.approx(250.0)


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


def test_wu_fields_default_to_none() -> None:
    config = load_config(REQUIRED_ENV)
    assert config.wu_station_id is None
    assert config.wu_api_key is None


def test_wu_fields_loaded_when_both_present() -> None:
    env = dict(REQUIRED_ENV)
    env["WU_STATION_ID"] = "KEXAMPLE2"
    env["WU_API_KEY"] = "wu-secret"
    config = load_config(env)
    assert config.wu_station_id == "KEXAMPLE2"
    assert config.wu_api_key == "wu-secret"


def test_wu_station_id_without_api_key_raises() -> None:
    env = dict(REQUIRED_ENV)
    env["WU_STATION_ID"] = "KEXAMPLE2"
    with pytest.raises(ConfigError):
        load_config(env)


def test_wu_api_key_without_station_id_raises() -> None:
    env = dict(REQUIRED_ENV)
    env["WU_API_KEY"] = "wu-secret"
    with pytest.raises(ConfigError):
        load_config(env)
