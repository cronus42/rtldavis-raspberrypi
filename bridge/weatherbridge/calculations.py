"""Derived meteorological values not directly provided by either sensor."""

from __future__ import annotations

import math

INHG_PER_HPA = 0.0295299830714


def dew_point_f(temp_f: float, relative_humidity_pct: float) -> float:
    """Dew point in Fahrenheit via the Magnus formula.

    The formula is evaluated in Celsius (its natural units) and the result
    is converted back to Fahrenheit to match the Davis/PWSweather unit
    convention used everywhere else in this package.
    """
    temp_c = (temp_f - 32.0) * 5.0 / 9.0
    a, b = 17.625, 243.04
    rh_fraction = max(min(relative_humidity_pct, 100.0), 0.1) / 100.0
    gamma = math.log(rh_fraction) + (a * temp_c) / (b + temp_c)
    dew_point_c = (b * gamma) / (a - gamma)
    return dew_point_c * 9.0 / 5.0 + 32.0


def sea_level_pressure_inhg(
    station_pressure_hpa: float, elevation_m: float, temp_c: float
) -> float:
    """Reduce a station-level BME280 pressure reading to sea-level equivalent
    using the standard barometric formula, then convert hPa to inHg.

    ``elevation_m`` must be the station's height above sea level.
    """
    temp_k = temp_c + 273.15
    exponent = -5.257
    correction = 1.0 - (0.0065 * elevation_m) / (temp_k + 0.0065 * elevation_m)
    sea_level_hpa = station_pressure_hpa * correction**exponent
    return float(sea_level_hpa * INHG_PER_HPA)
