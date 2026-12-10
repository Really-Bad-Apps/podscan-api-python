"""Conversion between Podscan date strings and Unix timestamps.

Podscan sends and accepts dates as strings ("2024-07-03 15:44:25",
"2024-07-03", ISO 8601). This library exposes Unix timestamps (int seconds, UTC)
everywhere; datetime is used here only for parsing and formatting.
"""

from datetime import datetime, timezone

_NAIVE_FORMATS = ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d")


def parse_timestamp(value: str | int | float | None) -> int | None:
    """Parse a Podscan date value into a Unix timestamp, or None if empty/unparseable.

    Strings without a timezone are taken as UTC.
    """
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        try:
            return int(value)
        except (OverflowError, ValueError):  # inf / nan
            return None
    text = value.strip()
    if not text:
        return None
    for fmt in _NAIVE_FORMATS:
        try:
            parsed = datetime.strptime(text, fmt)
            return int(parsed.replace(tzinfo=timezone.utc).timestamp())
        except ValueError:
            continue
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return int(parsed.timestamp())


def format_datetime(timestamp: int) -> str:
    """Format a Unix timestamp as Podscan's "YYYY-MM-DD HH:MM:SS" (UTC)."""
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def format_date(timestamp: int) -> str:
    """Format a Unix timestamp as "YYYY-MM-DD" (UTC)."""
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).strftime("%Y-%m-%d")
