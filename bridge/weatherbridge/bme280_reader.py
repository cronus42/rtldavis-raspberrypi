"""Thin wrapper around the BME280 I2C pressure/temperature/humidity sensor.

Depends on ``smbus2`` and ``RPi.bme280`` (import name ``bme280``), which are
only installable/usable on the Raspberry Pi itself. Import is deferred and
guarded so this module can still be imported (e.g. for type-checking or in
unit tests that never call ``Bme280Reader.read``) on non-Pi machines.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import bme280 as bme280_lib
    import smbus2
else:
    try:
        import bme280 as bme280_lib
        import smbus2
    except ImportError:  # pragma: no cover - exercised only on the Pi
        smbus2 = None
        bme280_lib = None

DEFAULT_I2C_PORT = 1
CANDIDATE_ADDRESSES = (0x76, 0x77)


@dataclass
class Bme280Sample:
    pressure_hpa: float
    temperature_c: float
    humidity_pct: float


class Bme280Reader:
    """Lazily opens the I2C bus and loads calibration params on first read."""

    def __init__(self, port: int = DEFAULT_I2C_PORT, address: int | None = None) -> None:
        if smbus2 is None or bme280_lib is None:
            raise RuntimeError(
                "smbus2/RPi.bme280 not installed; this must run in the Pi's venv"
            )
        self._port = port
        self._address: int | None = address
        self._bus: object | None = None
        self._calibration_params: object | None = None

    def _ensure_open(self) -> None:
        if self._bus is not None:
            return
        self._bus = smbus2.SMBus(self._port)
        address = self._address if self._address is not None else self._detect_address()
        self._address = address
        self._calibration_params = bme280_lib.load_calibration_params(self._bus, address)

    def _detect_address(self) -> int:
        assert self._bus is not None
        for candidate in CANDIDATE_ADDRESSES:
            try:
                bme280_lib.load_calibration_params(self._bus, candidate)
                return candidate
            except OSError:
                continue
        raise RuntimeError(f"No BME280 found at addresses {CANDIDATE_ADDRESSES}")

    def read(self) -> Bme280Sample:
        self._ensure_open()
        assert self._bus is not None and self._calibration_params is not None
        data = bme280_lib.sample(self._bus, self._address, self._calibration_params)
        return Bme280Sample(
            pressure_hpa=data.pressure,
            temperature_c=data.temperature,
            humidity_pct=data.humidity,
        )
