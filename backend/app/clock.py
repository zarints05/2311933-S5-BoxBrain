"""Time and request helpers used everywhere."""

from datetime import datetime, timezone

from fastapi import Request


def now() -> datetime:
    """The current time in UTC (we always store UTC)."""
    return datetime.now(timezone.utc)


def utc(moment: datetime | None) -> datetime | None:
    """SQLite forgets the time zone when it saves a time. We always saved UTC, so we put it back."""
    if moment is not None and moment.tzinfo is None:
        return moment.replace(tzinfo=timezone.utc)
    return moment


def ip_of(request: Request) -> str:
    """The caller's IP address. Vercel puts the real one first in X-Forwarded-For."""
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "?"


def browser_of(request: Request) -> str:
    """A short browser name from the User-Agent header, e.g. "Chrome"."""
    agent = request.headers.get("user-agent", "")
    for key, name in [("Edg/", "Edge"), ("Firefox/", "Firefox"), ("Chrome/", "Chrome"), ("Safari/", "Safari")]:
        if key in agent:
            return name
    return agent[:40] or "Unknown"
