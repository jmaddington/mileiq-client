"""Date helpers matching the API's UTC ISO-8601 with milliseconds + 'Z' format."""

from __future__ import annotations

from datetime import datetime, timezone


def to_iso_z(dt: datetime) -> str:
    """Format a datetime as e.g. '2026-05-01T04:00:00.000Z' (UTC, millisecond precision).

    Naive datetimes are assumed to be UTC.
    """
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    dt = dt.astimezone(timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%S.") + f"{dt.microsecond // 1000:03d}Z"
