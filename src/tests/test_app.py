from datetime import datetime, time, timezone

from octosynk.app import get_effective_off_peak_start
from octosynk.octopus import Dispatch


def utc(hour: int, minute: int = 0) -> datetime:
    return datetime(2024, 1, 1, hour, minute, tzinfo=timezone.utc)


OFF_PEAK_START = time(23, 30)


def test_no_dispatches_returns_configured_start():
    assert get_effective_off_peak_start([], OFF_PEAK_START) == OFF_PEAK_START


def test_contiguous_dispatch_extends_start():
    dispatches = [Dispatch(start_datetime_utc=utc(22), end_datetime_utc=utc(23, 30))]
    assert get_effective_off_peak_start(dispatches, OFF_PEAK_START) == time(22, 0)


def test_non_contiguous_dispatch_unchanged():
    dispatches = [Dispatch(start_datetime_utc=utc(21), end_datetime_utc=utc(22))]
    assert get_effective_off_peak_start(dispatches, OFF_PEAK_START) == OFF_PEAK_START


def test_dispatch_ending_before_off_peak_unchanged():
    dispatches = [Dispatch(start_datetime_utc=utc(20), end_datetime_utc=utc(23))]
    assert get_effective_off_peak_start(dispatches, OFF_PEAK_START) == OFF_PEAK_START
