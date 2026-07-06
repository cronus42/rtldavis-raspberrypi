from datetime import UTC, datetime, timedelta

import pytest

from weatherbridge.rain_accumulator import RainAccumulator

UTC = UTC


def dt(minutes_from_epoch: float) -> datetime:
    return datetime(2026, 1, 1, 0, 0, 0, tzinfo=UTC) + timedelta(minutes=minutes_from_epoch)


def test_first_observation_records_no_rain() -> None:
    acc = RainAccumulator()
    now = dt(0)
    acc.update(10, now)
    assert acc.hourly_rain_in(now) == 0.0
    assert acc.daily_rain_in(now) == 0.0


def test_simple_increment_accumulates() -> None:
    acc = RainAccumulator()
    acc.update(10, dt(0))
    acc.update(13, dt(1))
    assert acc.hourly_rain_in(dt(1)) == pytest.approx(0.03)
    assert acc.daily_rain_in(dt(1)) == pytest.approx(0.03)


def test_counter_wraps_at_128() -> None:
    acc = RainAccumulator()
    acc.update(126, dt(0))
    acc.update(2, dt(1))  # wraps 126 -> 127 -> 0 -> 1 -> 2 = 4 clicks
    assert acc.hourly_rain_in(dt(1)) == pytest.approx(0.04)


def test_no_delta_when_counter_unchanged() -> None:
    acc = RainAccumulator()
    acc.update(50, dt(0))
    acc.update(50, dt(1))
    assert acc.hourly_rain_in(dt(1)) == 0.0


def test_hourly_window_expires_old_events() -> None:
    acc = RainAccumulator()
    acc.update(0, dt(0))
    acc.update(1, dt(0))  # +1 click at t=0
    acc.update(2, dt(30))  # +1 click at t=30min
    assert acc.hourly_rain_in(dt(30)) == pytest.approx(0.02)
    # at t=61, the window cutoff is t=1, so the t=0 click has expired
    # but the t=30 click is still within the trailing hour
    assert acc.hourly_rain_in(dt(61)) == pytest.approx(0.01)


def test_daily_total_resets_on_new_day() -> None:
    acc = RainAccumulator()
    acc.update(0, dt(0))
    acc.update(5, dt(1))  # 5 clicks on day 1
    day1_end = dt(1)
    assert acc.daily_rain_in(day1_end) == pytest.approx(0.05)

    next_day = day1_end + timedelta(days=1)
    # No update yet on the new day: daily total for "now" on the new day is 0
    assert acc.daily_rain_in(next_day) == 0.0

    acc.update(7, next_day)  # +2 clicks on day 2
    assert acc.daily_rain_in(next_day) == pytest.approx(0.02)
