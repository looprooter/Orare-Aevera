"""
Phase 18D.5B — process-wide CalendarQueryAPI ownership.

Single lazy singleton for the application runtime. HTTP routes, COSMOLOGY AST
resolution, and other production paths must acquire CalendarQueryAPI here.
"""

from __future__ import annotations

import threading
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from CALENDAR.api.CalendarQueryAPI import CalendarQueryAPI

_lock = threading.Lock()
_instance: CalendarQueryAPI | None = None


def get_calendar_api() -> CalendarQueryAPI:
    """Return the shared CalendarQueryAPI, constructing it once on first use."""
    global _instance
    if _instance is not None:
        return _instance
    with _lock:
        if _instance is None:
            from CALENDAR.api.CalendarQueryAPI import CalendarQueryAPI

            _instance = CalendarQueryAPI()
        return _instance


def reset_calendar_api() -> None:
    """Clear the shared instance — development and tests only."""
    global _instance
    with _lock:
        _instance = None
