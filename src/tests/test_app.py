import json
from datetime import datetime, time, timezone
from unittest.mock import MagicMock

from octosynk.app import get_effective_off_peak_start
from octosynk.mqtt import MQTTClient
from octosynk.octopus import Dispatch
from octosynk.schedules import Schedule, ScheduleLine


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


def _mqtt_client() -> MQTTClient:
    client = MQTTClient.__new__(MQTTClient)
    client.config = MagicMock(mqtt_topic_prefix="octosynk")
    client.client = MagicMock()
    return client


class TestDashboardPublish:
    def test_publish_dispatches_serializes_json(self):
        client = _mqtt_client()
        dispatches = [
            Dispatch(start_datetime_utc=utc(22, 0), end_datetime_utc=utc(23, 0)),
            Dispatch(start_datetime_utc=utc(23, 30), end_datetime_utc=utc(0, 30)),
        ]

        client.publish_dispatches(dispatches)

        topic, payload = client.client.publish.call_args[0][:2]
        assert topic == "octosynk/dispatches"
        data = json.loads(payload)
        assert data == [
            {"start": "2024-01-01T22:00:00+00:00", "end": "2024-01-01T23:00:00+00:00"},
            {"start": "2024-01-01T23:30:00+00:00", "end": "2024-01-01T00:30:00+00:00"},
        ]

    def test_publish_schedule_serializes_all_six_slots(self):
        client = _mqtt_client()
        schedule = Schedule(
            *[
                ScheduleLine(
                    from_datetime=datetime(2024, 1, 1, h),
                    power_watts=8000,
                    target_soc=100 if h == 0 else 20,
                    charge=h == 0,
                    discharge=h == 23,
                )
                for h in range(0, 24, 4)[:6]
            ]
        )

        client.publish_schedule(schedule)

        topic, payload = client.client.publish.call_args[0][:2]
        assert topic == "octosynk/schedule"
        data = json.loads(payload)
        assert len(data) == 6
        assert data[0] == {
            "slot": 1,
            "start": "00:00",
            "power_watts": 8000,
            "target_soc": 100,
            "charge": True,
            "discharge": False,
        }
