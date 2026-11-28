import argparse
import logging
import os
from datetime import timedelta, timezone
from pathlib import Path

import duckdb
from dbt.cli.main import dbtRunner
from dlt import pipeline

from helpers.config import BOOKINGS_LOOKBACK_DAYS
from helpers.ducklake import CATALOG_PATH, DATA_PATH, connect, get_destination, maintain
from helpers.pipeline import BOOKINGS_INITIAL_START, MISSING_WORKOUT_ID, otf_source

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent


def get_bookings_start(*, full_refresh: bool = False) -> str:
    """Return the lower class-start bound for the bookings request.

    The API cannot filter by updated_at/created_at, so re-read a rolling window
    of recent classes. Anchoring on the latest past class already loaded means
    a long gap still catches up instead of skipping classes.
    """
    if full_refresh:
        return BOOKINGS_INITIAL_START

    try:
        con = connect(read_only=True)
        try:
            max_past_class = con.execute(
                "select max(class__starts_at) from ducklake.raw.bookings "
                "where class__starts_at < now()"
            ).fetchone()[0]
        finally:
            con.close()
    except duckdb.Error:
        logger.info("no existing bookings data; starting from %s", BOOKINGS_INITIAL_START)
        return BOOKINGS_INITIAL_START

    if max_past_class is None:
        return BOOKINGS_INITIAL_START

    start = max_past_class - timedelta(days=BOOKINGS_LOOKBACK_DAYS)
    return start.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_orange_theory(*, full_refresh: bool = False):
    pipe = pipeline(
        pipeline_name="rest_api_orange_theory",
        destination=get_destination(),
        dataset_name="raw",
    )

    bookings_start = get_bookings_start(full_refresh=full_refresh)
    logger.info("bookings class-start window starts at %s", bookings_start)

    load_info = pipe.run(
        otf_source(bookings_start=bookings_start),
        refresh="drop_sources" if full_refresh else None,
    )
    logger.info("dlt load finished: %s", load_info)
    return load_info


def validate_raw_data() -> None:
    """Fail fast if a load silently produced empty or known-bogus data."""
    con = connect(read_only=True)
    try:
        me_count = con.execute("select count(*) from ducklake.raw.me").fetchone()[0]
        if me_count != 1:
            raise RuntimeError(f"expected exactly one `me` row, found {me_count}")

        bookings_count, unique_bookings = con.execute(
            "select count(*), count(distinct id) from ducklake.raw.bookings"
        ).fetchone()
        if bookings_count == 0:
            raise RuntimeError("bookings table is empty; check auth and the API response")
        if bookings_count != unique_bookings:
            raise RuntimeError(
                f"bookings table has duplicate ids ({bookings_count} rows, "
                f"{unique_bookings} distinct)"
            )

        junk_telemetry_count = con.execute(
            "select count(*) from ducklake.raw.telemetry where class_history_uuid = ?",
            [MISSING_WORKOUT_ID],
        ).fetchone()[0]
        if junk_telemetry_count:
            raise RuntimeError(
                f"found {junk_telemetry_count} telemetry rows for "
                f"{MISSING_WORKOUT_ID!r}; run with --full-refresh"
            )
    finally:
        con.close()

    logger.info("validated raw data: me=%s bookings=%s", me_count, bookings_count)


def run_dbt(*, full_refresh: bool = False) -> None:
    os.environ["OTF_DUCKLAKE_CATALOG"] = str(CATALOG_PATH)
    os.environ["OTF_DUCKLAKE_DATA"] = str(DATA_PATH)
    dbt = dbtRunner()
    cli_args = [
        "build",
        "--project-dir",
        str(PROJECT_ROOT / "duck_dbt"),
        "--profiles-dir",
        str(PROJECT_ROOT / "duck_dbt"),
    ]

    if full_refresh:
        cli_args.append("--full-refresh")

    result = dbt.invoke(cli_args)
    if not result.success:
        raise RuntimeError(f"dbt failed: {result.exception}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "-f",
        "--full-refresh",
        help="replace all raw tables, extracting bookings from January 1 of the current year",
        action="store_true",
    )
    parser.add_argument(
        "--skip-dbt",
        help="extract and validate raw data without running dbt",
        action="store_true",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO)

    load_orange_theory(full_refresh=args.full_refresh)
    validate_raw_data()
    maintain()
    logger.info("DuckLake maintenance complete")
    if not args.skip_dbt:
        run_dbt(full_refresh=args.full_refresh)


if __name__ == "__main__":
    main()
