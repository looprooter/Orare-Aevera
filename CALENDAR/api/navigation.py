"""Calendar navigation helpers — not part of UI layout rendering."""

from __future__ import annotations

from CALENDAR.indexer.calendar.instances import CalendarRegistry
from CALENDAR.indexer.dynamic.instances import DynamicCycleRegistry
from CALENDAR.indexer.dynamic.lookup import calendar_solar_year_index_at


def zodiac_window_index_at(
    dynamic_registry: DynamicCycleRegistry,
    mayan_atomic_s: float,
) -> int | None:
    for i, window in enumerate(dynamic_registry.zodiac_windows):
        if window.start.mayan_atomic_s <= mayan_atomic_s < window.end.mayan_atomic_s:
            return i
    return None


def first_zodiac_window_in_year(
    dynamic_registry: DynamicCycleRegistry,
    calendar_registry: CalendarRegistry,
    calendar_solar_year_index: int,
) -> int | None:
    for i, window in enumerate(dynamic_registry.zodiac_windows):
        if calendar_solar_year_index_at(
            dynamic_registry,
            window.start.mayan_atomic_s,
            calendar_registry=calendar_registry,
        ) == calendar_solar_year_index:
            return i
    return None
