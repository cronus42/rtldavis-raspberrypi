"""Runtime configuration loaded from environment variables.

On the Pi this is populated via ``/etc/default/weatherbridge``, sourced by
the systemd unit's ``EnvironmentFile=`` directive. The API key and any other
secrets live only in that file, never in this repository.
"""

from __future__ import annotations

import os
from dataclasses import dataclass


class ConfigError(RuntimeError):
    pass


@dataclass(frozen=True)
class Config:
    station_id: str
    api_key: str
    station_elevation_m: float
    listen_host: str = "127.0.0.1"
    listen_port: int = 8081
    upload_interval_seconds: float = 60.0
    bme280_i2c_address: int | None = None
    wu_station_id: str | None = None
    wu_api_key: str | None = None


def load_config(env: dict[str, str] | None = None) -> Config:
    source = env if env is not None else os.environ
    try:
        station_id = source["PWS_STATION_ID"]
        api_key = source["PWS_API_KEY"]
        elevation_m = float(source["STATION_ELEVATION_M"])
    except KeyError as exc:
        raise ConfigError(f"Missing required environment variable: {exc.args[0]}") from exc
    except ValueError as exc:
        raise ConfigError(f"Invalid STATION_ELEVATION_M: {exc}") from exc

    address_raw = source.get("BME280_I2C_ADDRESS")
    address = int(address_raw, 0) if address_raw else None

    wu_station_id = source.get("WU_STATION_ID") or None
    wu_api_key = source.get("WU_API_KEY") or None
    if bool(wu_station_id) != bool(wu_api_key):
        raise ConfigError("WU_STATION_ID and WU_API_KEY must both be set or both be unset")

    return Config(
        station_id=station_id,
        api_key=api_key,
        station_elevation_m=elevation_m,
        listen_host=source.get("BRIDGE_LISTEN_HOST", "127.0.0.1"),
        listen_port=int(source.get("BRIDGE_LISTEN_PORT", "8081")),
        upload_interval_seconds=float(source.get("UPLOAD_INTERVAL_SECONDS", "60")),
        bme280_i2c_address=address,
        wu_station_id=wu_station_id,
        wu_api_key=wu_api_key,
    )
