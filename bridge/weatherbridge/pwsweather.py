"""Uploads weather observations to PWSweather's submitwx endpoint.

This follows the Weather-Underground-compatible "submitwx" protocol that
PWSweather documents: a GET request with query parameters, ``action=updateraw``.
"""

from __future__ import annotations

import logging
import time
import urllib.error
import urllib.parse
import urllib.request

logger = logging.getLogger(__name__)

SUBMIT_URL = "https://pwsupdate.pwsweather.com/api/v1/submitwx"


class PWSUploadError(RuntimeError):
    def __init__(self, status: int | None, message: str) -> None:
        self.status = status
        self.message = message
        super().__init__(f"PWSweather upload failed (status={status}): {message}")


def submit(
    params: dict[str, str],
    *,
    max_retries: int = 3,
    backoff_seconds: float = 2.0,
    timeout_seconds: float = 10.0,
) -> str:
    """POST observation params to PWSweather, retrying transient failures.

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
                    raise PWSUploadError(response.status, body)
                logger.info("PWSweather upload succeeded: %s", body.strip())
                return str(body)
        except (urllib.error.URLError, PWSUploadError) as exc:
            last_error = exc
            logger.warning("PWSweather upload attempt %d/%d failed: %s", attempt, max_retries, exc)
            if attempt < max_retries:
                time.sleep(backoff_seconds * attempt)

    assert last_error is not None
    raise last_error
