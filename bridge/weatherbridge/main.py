"""Entry point: runs the rtldavis HTTP receiver, periodic BME280 polling, and
periodic PWSweather/Wunderground uploads."""

from __future__ import annotations

import logging
import threading
import time
from datetime import UTC, datetime

from weatherbridge.bme280_reader import Bme280Reader
from weatherbridge.config import load_config
from weatherbridge.pwsweather import submit as submit_pwsweather
from weatherbridge.server import run_server
from weatherbridge.weather_state import WeatherState
from weatherbridge.wunderground import submit as submit_wunderground

logger = logging.getLogger(__name__)

BME280_POLL_INTERVAL_SECONDS = 10.0


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = load_config()
    state = WeatherState(config.station_elevation_m, config.station_id)
    lock = threading.Lock()

    run_server(state, lock, config.listen_host, config.listen_port)

    reader = Bme280Reader(address=config.bme280_i2c_address)
    stop = threading.Event()

    def poll_bme280() -> None:
        while not stop.is_set():
            try:
                sample = reader.read()
                with lock:
                    state.update_from_bme280(sample.pressure_hpa, sample.temperature_c)
            except Exception:
                logger.exception("Failed to read BME280")
            stop.wait(BME280_POLL_INTERVAL_SECONDS)

    def upload_loop() -> None:
        while not stop.is_set():
            stop.wait(config.upload_interval_seconds)
            now = datetime.now(UTC)
            with lock:
                if not state.has_min_data():
                    continue
                pwsweather_params = state.build_submitwx_params(config.api_key, now)
                wu_params = None
                if config.wu_station_id and config.wu_api_key:
                    wu_params = state.build_submitwx_params(
                        config.wu_api_key, now, station_id=config.wu_station_id
                    )
            try:
                submit_pwsweather(pwsweather_params)
            except Exception:
                logger.exception("Failed to upload to PWSweather")
            if wu_params is not None:
                try:
                    submit_wunderground(wu_params)
                except Exception:
                    logger.exception("Failed to upload to Wunderground")

    threading.Thread(target=poll_bme280, daemon=True).start()
    threading.Thread(target=upload_loop, daemon=True).start()

    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        stop.set()


if __name__ == "__main__":
    main()
