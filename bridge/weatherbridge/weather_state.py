"""Combines the latest Davis station reading with the latest BME280 reading
into the parameter set PWSweather's submitwx endpoint expects.

Not thread-safe by itself: callers that mutate/read from multiple threads
must hold their own lock around calls into this module (see ``main.py``).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from weatherbridge.calculations import dew_point_f, sea_level_pressure_inhg
from weatherbridge.rain_accumulator import RainAccumulator


@dataclass
class DavisReading:
    temp_f: float | None = None
    humidity_pct: float | None = None
    wind_speed_mph: float | None = None
    wind_direction_deg: float | None = None


@dataclass
class BmeReading:
    pressure_hpa: float | None = None
    temp_c: float | None = None


def _f_to_c(temp_f: float) -> float:
    return (temp_f - 32.0) * 5.0 / 9.0


def _parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value)


class WeatherState:
    def __init__(
        self,
        station_elevation_m: float,
        station_id: str,
        software_type: str = "rtldavis-weatherbridge",
    ) -> None:
        self.station_elevation_m = station_elevation_m
        self.station_id = station_id
        self.software_type = software_type
        self.davis = DavisReading()
        self.bme = BmeReading()
        self.rain = RainAccumulator()

    def update_from_davis(self, payload: dict[str, Any]) -> None:
        """Apply one WeatherDatum JSON payload as POSTed by rtldavis' -gs flag."""
        if temperature := payload.get("temperature"):
            self.davis.temp_f = temperature["value"]
        if wind := payload.get("wind"):
            self.davis.wind_speed_mph = wind["speed"]
            self.davis.wind_direction_deg = wind["direction"]
        if humidity := payload.get("humidity"):
            self.davis.humidity_pct = humidity["value"]
        if rainfall := payload.get("rainfall"):
            self.rain.update(rainfall["total_clicks"], _parse_time(rainfall["received_at"]))

    def update_from_bme280(self, pressure_hpa: float, temp_c: float) -> None:
        self.bme.pressure_hpa = pressure_hpa
        self.bme.temp_c = temp_c

    def has_min_data(self) -> bool:
        return self.davis.temp_f is not None and self.bme.pressure_hpa is not None

    def build_submitwx_params(
        self, api_key: str, now: datetime, station_id: str | None = None
    ) -> dict[str, str]:
        params: dict[str, str] = {
            "ID": station_id if station_id is not None else self.station_id,
            "PASSWORD": api_key,
            "dateutc": now.astimezone(UTC).strftime("%Y-%m-%d %H:%M:%S"),
            "action": "updateraw",
            "softwaretype": self.software_type,
        }

        if self.davis.temp_f is not None:
            params["tempf"] = f"{self.davis.temp_f:.1f}"
        if self.davis.humidity_pct is not None:
            params["humidity"] = f"{self.davis.humidity_pct:.0f}"
        if self.davis.temp_f is not None and self.davis.humidity_pct is not None:
            dewpt = dew_point_f(self.davis.temp_f, self.davis.humidity_pct)
            params["dewptf"] = f"{dewpt:.1f}"
        if self.davis.wind_direction_deg is not None:
            params["winddir"] = f"{self.davis.wind_direction_deg:.0f}"
        if self.davis.wind_speed_mph is not None:
            params["windspeedmph"] = f"{self.davis.wind_speed_mph:.1f}"

        params["rainin"] = f"{self.rain.hourly_rain_in(now):.2f}"
        params["dailyrainin"] = f"{self.rain.daily_rain_in(now):.2f}"

        if self.bme.pressure_hpa is not None:
            if self.bme.temp_c is not None:
                temp_c_for_correction = self.bme.temp_c
            elif self.davis.temp_f is not None:
                temp_c_for_correction = _f_to_c(self.davis.temp_f)
            else:
                temp_c_for_correction = 15.0  # ISA standard temperature fallback
            baromin = sea_level_pressure_inhg(
                self.bme.pressure_hpa, self.station_elevation_m, temp_c_for_correction
            )
            params["baromin"] = f"{baromin:.2f}"

        return params
