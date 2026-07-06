"""Tracks incremental rainfall from the Davis ISS rain-click counter.

The ISS reports a raw counter that increments once per 0.01in bucket tip.
rtldavis's own decoder masks it to 7 bits (see upstream processor/decode.go
comment: "ignore the high bit because apparently some counters wrap at 128
and others at 256, and it doesn't matter"), so this module treats it as
wrapping modulo 128 and derives:

- a rolling trailing-60-minute total (PWSweather's ``rainin``)
- a since-local-midnight total (PWSweather's ``dailyrainin``)
"""

from __future__ import annotations

from collections import deque
from datetime import date, datetime, timedelta

CLICK_SIZE_IN = 0.01
COUNTER_MODULUS = 128
HOURLY_WINDOW = timedelta(hours=1)


class RainAccumulator:
    def __init__(self) -> None:
        self._last_count: int | None = None
        self._events: deque[tuple[datetime, float]] = deque()
        self._daily_total_in = 0.0
        self._daily_date: date | None = None

    def update(self, total_clicks: int, now: datetime) -> None:
        """Record a new raw counter reading observed at ``now``."""
        count = total_clicks % COUNTER_MODULUS
        if self._last_count is not None:
            delta = (count - self._last_count) % COUNTER_MODULUS
            if delta:
                self._record(delta * CLICK_SIZE_IN, now)
        self._last_count = count

    def _record(self, inches: float, now: datetime) -> None:
        self._events.append((now, inches))
        self._prune(now)
        today = now.date()
        if self._daily_date != today:
            self._daily_date = today
            self._daily_total_in = 0.0
        self._daily_total_in += inches

    def _prune(self, now: datetime) -> None:
        cutoff = now - HOURLY_WINDOW
        while self._events and self._events[0][0] < cutoff:
            self._events.popleft()

    def hourly_rain_in(self, now: datetime) -> float:
        self._prune(now)
        return sum(inches for _, inches in self._events)

    def daily_rain_in(self, now: datetime) -> float:
        if self._daily_date != now.date():
            return 0.0
        return self._daily_total_in
