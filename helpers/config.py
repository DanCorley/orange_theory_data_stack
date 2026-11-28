import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")


def env_int(name: str, default: int) -> int:
    """Read an integer environment variable, raising a clear error if invalid."""
    raw = os.getenv(name)
    if raw is None or raw == "":
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer, got {raw!r}") from exc


BOOKINGS_LOOKBACK_DAYS = env_int("OTF_BOOKINGS_LOOKBACK_DAYS", 30)
BOOKINGS_LOOKAHEAD_DAYS = env_int("OTF_BOOKINGS_LOOKAHEAD_DAYS", 30)
