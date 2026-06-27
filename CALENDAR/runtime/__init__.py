"""CALENDAR runtime service layer — process-wide singleton ownership."""

from CALENDAR.runtime.calendar_service import get_calendar_api, reset_calendar_api

__all__ = [
    "get_calendar_api",
    "reset_calendar_api",
]
