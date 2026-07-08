import io
import urllib.error
from unittest.mock import patch

import pytest

from weatherbridge.wunderground import WUUploadError, submit


class FakeResponse:
    def __init__(self, status: int, body: bytes) -> None:
        self.status = status
        self._body = io.BytesIO(body)

    def read(self) -> bytes:
        return self._body.read()

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *args: object) -> None:
        return None


def test_submit_success_returns_body() -> None:
    with patch("weatherbridge.wunderground.urllib.request.urlopen") as mock_urlopen:
        mock_urlopen.return_value = FakeResponse(200, b"success")
        result = submit({"ID": "KEXAMPLE1", "PASSWORD": "x"})
    assert result == "success"
    mock_urlopen.assert_called_once()


def test_submit_retries_on_url_error_then_succeeds() -> None:
    with patch("weatherbridge.wunderground.urllib.request.urlopen") as mock_urlopen, \
         patch("weatherbridge.wunderground.time.sleep") as mock_sleep:
        mock_urlopen.side_effect = [
            urllib.error.URLError("temporary failure"),
            FakeResponse(200, b"success"),
        ]
        result = submit({"ID": "KEXAMPLE1", "PASSWORD": "x"}, max_retries=3)
    assert result == "success"
    assert mock_urlopen.call_count == 2
    mock_sleep.assert_called_once()


def test_submit_raises_after_exhausting_retries() -> None:
    with patch("weatherbridge.wunderground.urllib.request.urlopen") as mock_urlopen, \
         patch("weatherbridge.wunderground.time.sleep"):
        mock_urlopen.side_effect = urllib.error.URLError("still failing")
        with pytest.raises(urllib.error.URLError):
            submit({"ID": "KEXAMPLE1", "PASSWORD": "x"}, max_retries=2)
    assert mock_urlopen.call_count == 2


def test_submit_raises_wu_upload_error_on_4xx() -> None:
    with patch("weatherbridge.wunderground.urllib.request.urlopen") as mock_urlopen, \
         patch("weatherbridge.wunderground.time.sleep"):
        mock_urlopen.return_value = FakeResponse(401, b"invalid password")
        with pytest.raises(WUUploadError):
            submit({"ID": "KEXAMPLE1", "PASSWORD": "wrong"}, max_retries=1)
