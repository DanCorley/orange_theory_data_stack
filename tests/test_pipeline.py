from datetime import datetime, timedelta, timezone

import duckdb
import pytest
from dlt.sources.helpers.rest_client.exceptions import IgnoreResponseException
from requests.models import Response

import otf_pipeline
from helpers.config import env_int
from helpers.pipeline import (
    BOOKINGS_INITIAL_START,
    MISSING_WORKOUT_ID,
    add_workout_id_field,
    ignore_empty_response,
)


class _FakeResult:
    def __init__(self, value):
        self._value = value

    def fetchone(self):
        return (self._value,)


class _FakeConnection:
    def __init__(self, value):
        self._value = value

    def execute(self, *args, **kwargs):
        return _FakeResult(self._value)

    def close(self):
        pass


@pytest.mark.parametrize(
    ("record", "has_workout", "workout_id"),
    [
        ({"id": "b1", "workout": {"id": "w1"}}, True, "w1"),
        ({"id": "b2"}, False, MISSING_WORKOUT_ID),
        ({"id": "b3", "workout": {}}, False, MISSING_WORKOUT_ID),
        ({"id": "b4", "workout": {"foo": "bar"}}, False, MISSING_WORKOUT_ID),
    ],
)
def test_add_workout_id_field(record, has_workout, workout_id):
    result = add_workout_id_field(record)
    assert result["has_workout"] is has_workout
    assert result["workout"]["id"] == workout_id


def test_ignore_empty_response():
    response = Response()
    response.status_code = 200
    response._content = b""

    with pytest.raises(IgnoreResponseException):
        ignore_empty_response(response)

    response._content = b'{"ok": true}'
    assert ignore_empty_response(response) is response


def test_env_int(monkeypatch):
    monkeypatch.delenv("OTF_TEST_INT", raising=False)
    assert env_int("OTF_TEST_INT", 30) == 30

    monkeypatch.setenv("OTF_TEST_INT", "45")
    assert env_int("OTF_TEST_INT", 30) == 45

    monkeypatch.setenv("OTF_TEST_INT", "not-a-number")
    with pytest.raises(ValueError, match="must be an integer"):
        env_int("OTF_TEST_INT", 30)


def test_get_bookings_start_without_data(monkeypatch):
    def missing_catalog(*args, **kwargs):
        raise duckdb.Error("no DuckLake catalog")

    monkeypatch.setattr(otf_pipeline, "connect", missing_catalog)
    assert otf_pipeline.get_bookings_start() == BOOKINGS_INITIAL_START


def test_get_bookings_start_uses_latest_past_class(monkeypatch):
    class_start = datetime(2026, 1, 15, 12, tzinfo=timezone.utc)
    monkeypatch.setattr(otf_pipeline, "connect", lambda **kwargs: _FakeConnection(class_start))

    expected = (class_start - timedelta(days=otf_pipeline.BOOKINGS_LOOKBACK_DAYS)).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )
    assert otf_pipeline.get_bookings_start() == expected
    assert otf_pipeline.get_bookings_start(full_refresh=True) == BOOKINGS_INITIAL_START
