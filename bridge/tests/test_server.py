import json
import threading
import urllib.error
import urllib.request

from weatherbridge.server import run_server
from weatherbridge.weather_state import WeatherState


def test_server_accepts_valid_payload_and_returns_201() -> None:
    state = WeatherState(station_elevation_m=289.6, station_id="KORNEWBE77")
    lock = threading.Lock()
    server = run_server(state, lock, "127.0.0.1", 0)
    port = server.server_address[1]
    try:
        payload = {
            "temperature": {
                "value": 68.0,
                "received_at": "2026-07-06T12:00:00+00:00",
                "raw_message": "",
            },
        }
        request = urllib.request.Request(
            f"http://127.0.0.1:{port}/weather",
            data=json.dumps(payload).encode("utf-8"),
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=5) as response:
            assert response.status == 201
        with lock:
            assert state.davis.temp_f == 68.0
    finally:
        server.shutdown()


def test_server_returns_400_on_invalid_json() -> None:
    state = WeatherState(station_elevation_m=289.6, station_id="KORNEWBE77")
    lock = threading.Lock()
    server = run_server(state, lock, "127.0.0.1", 0)
    port = server.server_address[1]
    try:
        request = urllib.request.Request(
            f"http://127.0.0.1:{port}/weather",
            data=b"not json",
            method="POST",
        )
        try:
            urllib.request.urlopen(request, timeout=5)
            raised = False
        except urllib.error.HTTPError as exc:
            raised = True
            assert exc.code == 400
        assert raised
    finally:
        server.shutdown()
