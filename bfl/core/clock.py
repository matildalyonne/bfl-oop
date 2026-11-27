"""Injectable clock. ALWAYS use clock.now()/clock.today() - never datetime.now() - so tests can fake time."""
from __future__ import annotations

from datetime import date, datetime

_fixed: datetime | None = None


def now() -> datetime:
    return _fixed if _fixed is not None else datetime.now()


def today() -> date:
    return now().date()


def set_fixed_now(value: datetime) -> None:
    """Freeze time (tests / demo)."""
    global _fixed
    _fixed = value


def reset() -> None:
    global _fixed
    _fixed = None
