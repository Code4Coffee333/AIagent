"""Current date and time tool with optional IANA timezone support."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

try:
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
except ImportError:  # pragma: no cover
    ZoneInfo = None  # type: ignore[assignment]
    ZoneInfoNotFoundError = Exception  # type: ignore[assignment,misc]


def get_current_datetime(timezone_name: Optional[str] = None) -> str:
    """Return the current date and time, optionally in the requested IANA timezone."""
    if timezone_name and timezone_name.strip():
        tz_str = timezone_name.strip()
        if tz_str.upper() == "UTC":
            now = datetime.now(timezone.utc)
            return f"Current date/time (UTC): {now.strftime('%Y-%m-%d %H:%M:%S %Z')} ({now.strftime('%A')})"
        if ZoneInfo is None:
            return "Error: zoneinfo is unavailable in this Python environment."
        try:
            tz = ZoneInfo(tz_str)
        except ZoneInfoNotFoundError:
            return (
                f"Error: Unknown timezone '{tz_str}'. "
                "Use an IANA timezone name such as 'UTC', 'Asia/Kolkata', "
                "'America/New_York', or 'Europe/London'."
            )
        now = datetime.now(tz)
        return (
            f"Current date/time ({tz_str}): "
            f"{now.strftime('%Y-%m-%d %H:%M:%S %Z%z')} ({now.strftime('%A')})"
        )

    local_now = datetime.now().astimezone()
    utc_now = datetime.now(timezone.utc)
    return (
        f"Local date/time: {local_now.strftime('%Y-%m-%d %H:%M:%S %Z%z')} ({local_now.strftime('%A')})\n"
        f"UTC date/time:   {utc_now.strftime('%Y-%m-%d %H:%M:%S UTC')} ({utc_now.strftime('%A')})"
    )

