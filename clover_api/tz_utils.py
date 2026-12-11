"""
Shared timezone conversion helpers for Yellow Rose BBQ.
All Clover POS timestamps in SQLite are stored as naive UTC strings.
All shop business dates and service hours MUST be bucketed in America/New_York.
"""

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

SHOP_TZ = ZoneInfo("America/New_York")


def utc_naive_to_local(ts_val) -> datetime:
    """Convert a naive-UTC ISO/SQLite timestamp string or datetime to America/New_York."""
    if isinstance(ts_val, datetime):
        dt = ts_val
    else:
        s = str(ts_val).strip().replace("Z", "+00:00")
        dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(SHOP_TZ)


def utc_to_et_date_str(ts_val) -> str:
    """Return YYYY-MM-DD in America/New_York for a naive-UTC timestamp."""
    return utc_naive_to_local(ts_val).strftime("%Y-%m-%d")


def utc_to_et_hour(ts_val) -> int:
    """Return 0-23 integer hour in America/New_York for a naive-UTC timestamp."""
    return utc_naive_to_local(ts_val).hour


def now_et() -> datetime:
    """Return current timezone-aware datetime in America/New_York."""
    return datetime.now(SHOP_TZ)


def utc_ms_to_et_date_hour(ts_ms: int | float) -> tuple[str, int]:
    """Convert Unix epoch milliseconds (UTC) to (YYYY-MM-DD, 0-23 hour) in America/New_York."""
    dt = datetime.fromtimestamp(float(ts_ms) / 1000.0, tz=timezone.utc).astimezone(SHOP_TZ)
    return dt.strftime("%Y-%m-%d"), dt.hour
