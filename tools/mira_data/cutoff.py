"""One explicit date boundary for research inputs (day-level, not intraday)."""
from __future__ import annotations
from datetime import date
from .net import FetchError


def as_of_date(value: str | None) -> str:
    """Reject invalid/future cutoffs rather than treating them as live data."""
    if value is None:
        return date.today().isoformat()
    try:
        parsed = date.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        raise FetchError("source_gap: as_of must be YYYY-MM-DD") from exc
    if parsed.isoformat() != value or parsed > date.today():
        raise FetchError("source_gap: as_of must be a valid non-future YYYY-MM-DD")
    return value


def on_or_before(value: object, cutoff: str) -> bool:
    """Unknown or malformed timestamps do not satisfy a date gate."""
    try:
        parsed = date.fromisoformat(value)
        return parsed.isoformat() == value and parsed.isoformat() <= cutoff
    except (TypeError, ValueError):
        return False
