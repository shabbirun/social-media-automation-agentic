import re
from datetime import datetime, timedelta, timezone


def normalize_slug(timeframe: str) -> str:
    return timeframe.strip().lower().replace(" ", "-")


def parse_timeframe(timeframe: str) -> tuple[datetime, str]:
    """Parse a human timeframe string into (cutoff_datetime, normalized_slug).

    Supported: "last N days", "last week", "last month"
    """
    slug = normalize_slug(timeframe)
    now = datetime.now(tz=timezone.utc)

    # "last N days"
    m = re.match(r"^last-(\d+)-days$", slug)
    if m:
        days = int(m.group(1))
        return now - timedelta(days=days), slug

    if slug == "last-week":
        return now - timedelta(weeks=1), slug

    if slug == "last-month":
        # Subtract 30 days as a simple approximation
        return now - timedelta(days=30), slug

    raise ValueError(f"Unrecognized timeframe: '{timeframe}'. "
                     f"Supported: 'last N days', 'last week', 'last month'")
