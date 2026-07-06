"""HTTP receiver for rtldavis' ``-gs`` JSON payloads.

rtldavis POSTs its combined WeatherDatum JSON and expects HTTP 201 on
success (see rtldavis processor/weather_processor.go sendData).
"""

from __future__ import annotations

import json
import logging
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from weatherbridge.weather_state import WeatherState

logger = logging.getLogger(__name__)


def make_handler(state: WeatherState, lock: threading.Lock) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format_str: str, *args: object) -> None:
            logger.debug("%s - %s", self.address_string(), format_str % args)

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", 0))
            raw = self.rfile.read(length)
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError:
                logger.warning("Received invalid JSON from rtldavis: %r", raw[:200])
                self.send_response(400)
                self.end_headers()
                return

            with lock:
                state.update_from_davis(payload)

            logger.info("Received Davis payload: %s", raw.decode("utf-8", errors="replace"))
            self.send_response(201)
            self.end_headers()

    return Handler


def run_server(
    state: WeatherState, lock: threading.Lock, host: str, port: int
) -> ThreadingHTTPServer:
    handler_cls = make_handler(state, lock)
    server = ThreadingHTTPServer((host, port), handler_cls)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    logger.info("Listening for rtldavis payloads on %s:%d", host, port)
    return server
