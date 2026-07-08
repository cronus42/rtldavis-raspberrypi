"""Uploads weather observations to Weather Underground's PWS endpoint.

Uses the same "submitwx" query-parameter protocol as pwsweather.py (ID,
PASSWORD, action=updateraw, etc.) against Wunderground's own endpoint.
"""

from __future__ import annotations

import logging
import time
import urllib.error
import urllib.parse
import urllib.request

logger = logging.getLogger(__name__)

SUBMIT_URL = "https://weatherstation.wunderground.com/weatherstation/updateweatherstation.php"


class WUUploadError(RuntimeError):
    def __init__(self, status: int | None, message: str) -> None:
        self.status = status
        self.message = message
        super().__init__(f"Wunderground upload failed (status={status}): {message}")


def submit(
    params: dict[str, str],
    *,
    max_retries: int = 3,
    backoff_seconds: float = 2.0,
    timeout_seconds: float = 10.0,
) -> str:
    """POST observation params to Wunderground, retrying transient failures.

    Returns the response body on success. Raises the last error encountered
    if all attempts fail.
    """
    url = f"{SUBMIT_URL}?{urllib.parse.urlencode(params)}"
    last_error: Exception | None = None

    for attempt in range(1, max_retries + 1):
        try:
            request = urllib.request.Request(url, method="GET")
            with urllib.request.urlopen(request, timeout=timeout_seconds) as response:
                body = response.read().decode("utf-8", errors="replace")
                if response.status >= 400:
                    raise WUUploadError(response.status, body)
                logger.info("Wunderground upload succeeded: %s", body.strip())
                return str(body)
        except (urllib.error.URLError, WUUploadError) as exc:
            last_error = exc
            logger.warning(
                "Wunderground upload attempt %d/%d failed: %s", attempt, max_retries, exc
            )
            if attempt < max_retries:
                time.sleep(backoff_seconds * attempt)

    assert last_error is not None
    raise last_error
