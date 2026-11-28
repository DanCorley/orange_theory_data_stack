import logging
from pathlib import Path

import duckdb
from dlt.destinations import ducklake
from dlt.destinations.impl.ducklake.configuration import DuckLakeCredentials

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DUCKLAKE_DIR = PROJECT_ROOT / "data" / "ducklake"
CATALOG_PATH = DUCKLAKE_DIR / "catalog.sqlite"
DATA_PATH = DUCKLAKE_DIR / "files"
DUCKLAKE_NAME = "ducklake"
VACUUM_RETENTION = "7 day"


def get_destination():
    """Return a dlt DuckLake destination backed by local SQLite + files."""
    DUCKLAKE_DIR.mkdir(parents=True, exist_ok=True)
    DATA_PATH.mkdir(parents=True, exist_ok=True)
    return ducklake(
        credentials=DuckLakeCredentials(
            ducklake_name=DUCKLAKE_NAME,
            catalog=f"sqlite:///{CATALOG_PATH}",
            storage=str(DATA_PATH),
        )
    )


def connect(*, read_only: bool = True) -> duckdb.DuckDBPyConnection:
    """Open a DuckDB connection with the DuckLake catalog attached."""
    con = duckdb.connect()
    con.execute("INSTALL ducklake; LOAD ducklake;")
    access = "READ_ONLY, " if read_only else ""
    con.execute(
        f"ATTACH 'ducklake:sqlite:{CATALOG_PATH}' AS {DUCKLAKE_NAME} "
        f"({access}DATA_PATH '{DATA_PATH}')"
    )
    return con


def maintain() -> None:
    """Compact DuckLake files and clean up old snapshots/files."""
    con = connect(read_only=False)
    try:
        con.execute(f"CALL ducklake_merge_adjacent_files('{DUCKLAKE_NAME}')")
        con.execute(
            f"CALL ducklake_expire_snapshots('{DUCKLAKE_NAME}', "
            f"older_than => now() - INTERVAL '{VACUUM_RETENTION}')"
        )
        con.execute(
            f"CALL ducklake_cleanup_old_files('{DUCKLAKE_NAME}', "
            f"older_than => now() - INTERVAL '{VACUUM_RETENTION}')"
        )
    finally:
        con.close()
