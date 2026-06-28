"""Calendar registry lookups — indexer truth only (Phase 12)."""

from __future__ import annotations

from CALENDAR.indexer.calendar.instances import (
    CalendarDayInstance,
    CalendarRegistry,
    EpochSegmentInstance,
)


def epoch_segment_at(
    calendar_registry: CalendarRegistry,
    mayan_atomic_s: float,
) -> EpochSegmentInstance | None:
    seg = calendar_registry.epoch_segment
    if seg is None:
        return None
    if seg.start_mayan_atomic_s <= mayan_atomic_s < seg.end_mayan_atomic_s:
        return seg
    return None


def calendar_days_for_window(
    calendar_registry: CalendarRegistry,
    zodiac_window_index: int,
) -> tuple[CalendarDayInstance, ...]:
    return tuple(
        d
        for d in calendar_registry.calendar_days
        if d.zodiac_window_index == zodiac_window_index
    )


def calendar_day_containing(
    calendar_registry: CalendarRegistry,
    mayan_atomic_s: float,
) -> CalendarDayInstance | None:
    for day in calendar_registry.calendar_days:
        if day.start_mayan_atomic_s <= mayan_atomic_s < day.end_mayan_atomic_s:
            return day
    return None
