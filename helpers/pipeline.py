from datetime import datetime, timedelta, timezone
from typing import Generator

import dlt
from dlt.extract.resource import DltResource
from dlt.sources.helpers.rest_client.exceptions import IgnoreResponseException
from dlt.sources.rest_api import RESTAPIConfig, rest_api_resources
from requests.models import Response

from .auth import get_id_token
from .config import BOOKINGS_LOOKAHEAD_DAYS

# Sentinel used only to let dlt resolve dependent resources for bookings that
# have no workout yet. Responses for this id are filtered out below.
MISSING_WORKOUT_ID = "__no_workout__"

# The bookings endpoint filters by class start time, not by created/updated
# timestamps. The pipeline uses a rolling class-start window instead. A full
# refresh starts at January 1 of the current year rather than all history.
BOOKINGS_INITIAL_START = datetime.now(timezone.utc).strftime("%Y-01-01T00:00:00Z")


def ignore_empty_response(response: Response) -> Response:
    """Ignore empty 200 responses instead of letting dlt parse them as data."""
    if not response.content:
        raise IgnoreResponseException
    return response


def add_workout_id_field(record: dict) -> dict:
    """Add a workout id to every booking so dlt can resolve child resources.

    Bookings without a workout get ``MISSING_WORKOUT_ID`` and are flagged with
    ``has_workout=False``. The dependent resources filter the sentinel out so
    no fake rows are written.
    """
    workout = record.get("workout") or {}
    record["has_workout"] = bool(workout.get("id"))
    if not workout.get("id"):
        record["workout"] = {"id": MISSING_WORKOUT_ID}
    return record


@dlt.source
def otf_source(
    bookings_start: str = BOOKINGS_INITIAL_START,
) -> Generator[DltResource, None, None]:
    id_token = get_id_token()

    config: RESTAPIConfig = {
        "client": {
            "base_url": "",
            "headers": {"Authorization": id_token},
        },
        "resource_defaults": {
            "primary_key": "id",
            # Always merge so nested tables get the `_dlt_root_id` column they
            # need for incremental merges. Full refreshes drop the raw tables
            # via dlt's `refresh` option instead.
            "write_disposition": "merge",
        },
        "resources": [
            {
                "name": "me",
                "endpoint": {
                    "path": "https://api.orangetheory.io/v1/people/me",
                    "data_selector": "$",
                    "paginator": "single_page",
                },
            },
            {
                "name": "bookings",
                "processing_steps": [
                    # make sure we have a workout key to resolve further endpoints
                    {"map": add_workout_id_field}
                ],
                "endpoint": {
                    "data_selector": "items",
                    "path": "https://api.orangetheory.io/v1/bookings/me",
                    "paginator": "single_page",
                    # The endpoint only filters on class start time. Fetch a
                    # rolling window around recent/future classes and merge.
                    # Cancellations are retained so updates are not lost.
                    "params": {
                        "starts_after": bookings_start,
                        "ends_before": (
                            datetime.now(timezone.utc) + timedelta(days=BOOKINGS_LOOKAHEAD_DAYS)
                        ).strftime("%Y-%m-%dT%H:%M:%SZ"),
                        "include_canceled": "true",
                    },
                },
            },
            {
                "name": "performance_summaries",
                "include_from_parent": ["id"],
                "endpoint": {
                    "path": "https://api.orangetheory.io/v1/performance-summaries/{resources.bookings.workout.id}",
                    "paginator": "single_page",
                    "response_actions": [
                        ignore_empty_response,
                        {"status_code": 204, "action": "ignore"},
                        {"status_code": 404, "action": "ignore"},
                    ],
                },
            },
            {
                "name": "body_composition",
                "primary_key": "scanResultUUId",
                "endpoint": {
                    "path": "https://api.orangetheory.co/member/members/{resources.me.mbo_client_id}/body-composition",
                    "paginator": "single_page",
                },
            },
            {
                "name": "heart_rate",
                "primary_key": "memberUuid",
                "endpoint": {
                    "path": "https://api.yuzu.orangetheory.com/v1/physVars/maxHr/history?memberUuid={resources.me.mbo_client_id}",
                    "paginator": "single_page",
                    "data_selector": "$",
                },
            },
            {
                "name": "telemetry",
                "primary_key": "classHistoryUuid",
                "include_from_parent": ["id"],
                "processing_steps": [
                    # the telemetry endpoint returns a bogus summary for the
                    # sentinel id instead of an empty response
                    {"filter": lambda row: row.get("classHistoryUuid") != MISSING_WORKOUT_ID}
                ],
                "endpoint": {
                    "path": "https://api.yuzu.orangetheory.com/v1/performance/summary",
                    "paginator": "single_page",
                    "data_selector": "$",
                    "params": {
                        "classHistoryUuid": "{resources.bookings.workout.id}",
                        "maxDataPoints": 150,
                    },
                    "response_actions": [
                        ignore_empty_response,
                        {"status_code": 204, "action": "ignore"},
                        {"status_code": 404, "action": "ignore"},
                    ],
                },
            },
            {
                "name": "challenges",
                "primary_key": ["ChallengeCategoryId", "ChallengeSubCategoryId"],
                "include_from_parent": ["mbo_client_id"],
                "endpoint": {
                    "path": "https://api.orangetheory.co/challenges/v3.1/member/{resources.me.mbo_client_id}",
                    "data_selector": "$.Dto[Programs,Challenges][*]",
                },
            },
            {
                "name": "challenge_activity",
                "primary_key": ["ChallengeCategoryId", "ChallengeName"],
                "include_from_parent": ["ChallengeSubCategoryId"],
                "max_table_nesting": 1,
                "endpoint": {
                    "path": "https://api.orangetheory.co/challenges/v3/member/{resources.challenges._me_mbo_client_id}/benchmarks",
                    "paginator": "single_page",
                    "data_selector": "$.Dto",
                    "params": {
                        "challengeTypeId": "{resources.challenges.ChallengeCategoryId}",
                        "challengeSubTypeId": "{resources.challenges.ChallengeSubCategoryId}",
                    },
                },
            },
            {
                # benchmarks have a different schema than challenges, but same endpoint
                "name": "benchmarks",
                "primary_key": ["EquipmentId", "EquipmentName"],
                "include_from_parent": ["mbo_client_id"],
                "endpoint": {
                    "path": "https://api.orangetheory.co/challenges/v3.1/member/{resources.me.mbo_client_id}",
                    "data_selector": "$.Dto.Benchmarks[*]",
                },
            },
            {
                "name": "benchmark_activity",
                "primary_key": ["ChallengeCategoryId", "EquipmentId"],
                "endpoint": {
                    "path": "https://api.orangetheory.co/challenges/v3/member/{resources.benchmarks._me_mbo_client_id}/benchmarks",
                    "paginator": "single_page",
                    "data_selector": "$.Dto",
                    "params": {
                        "challengeTypeId": "1",
                        "EquipmentId": "{resources.benchmarks.EquipmentId}",
                    },
                },
            },
        ],
    }

    yield from rest_api_resources(config)
