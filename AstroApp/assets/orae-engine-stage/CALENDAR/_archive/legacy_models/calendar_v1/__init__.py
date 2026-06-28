"""Compatibility shim — use CALENDAR.models.calendar_live (Phase 12)."""

from CALENDAR.models.calendar_live import (
    CALENDAR_MODEL_ID,
    COSMOLOGY_VERSION,
    CalendarLiveEngine,
    CalendarV1Builder,
)

__all__ = ["CALENDAR_MODEL_ID", "COSMOLOGY_VERSION", "CalendarLiveEngine", "CalendarV1Builder"]
