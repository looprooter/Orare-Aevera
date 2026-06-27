"""Calendar structure construction — anchor-first indexing (Phase 11.2)."""

from __future__ import annotations

from CALENDAR.indexer.calendar.anchor_containment import si_day_start
from CALENDAR.indexer.calendar.anchor_first import (
    build_calendar_structure_anchor_first,
    build_lunar_week_instances,
)
from CALENDAR.indexer.calendar.instances import (
    CalendarDayInstance,
    EpochSegmentInstance,
    LunarWeekInstance,
)
from CALENDAR.specifier import CalendarSpecification
from CALENDAR.indexer.dynamic.instances import LunarCycleInstance, ZodiacWindowInstance
from CALENDAR.events.graphs.horizon import HORIZON_START_MAYAN_ATOMIC_S
from CALENDAR.events.resolver.event_definition import BoundaryEvent


def build_epoch_segment(
    seasonal_events: tuple[BoundaryEvent, ...],
    *,
    horizon_start: float = HORIZON_START_MAYAN_ATOMIC_S,
) -> EpochSegmentInstance | None:
    """Mayan Epoch → first vernal equinox (Calendar Year 0)."""
    equinoxes = tuple(
        sorted(
            (e for e in seasonal_events if e.boundary_id == "vernal_equinox"),
            key=lambda e: e.mayan_atomic_s,
        )
    )
    if not equinoxes:
        return None
    first_ve = equinoxes[0]
    if first_ve.mayan_atomic_s <= horizon_start:
        return None
    return EpochSegmentInstance(
        start_mayan_atomic_s=horizon_start,
        end_mayan_atomic_s=first_ve.mayan_atomic_s,
        end=first_ve,
    )


def build_calendar_days(
    windows: tuple[ZodiacWindowInstance, ...],
    spec: CalendarSpecification,
    *,
    seasonal_events: tuple[BoundaryEvent, ...] | None = None,
) -> tuple[CalendarDayInstance, ...]:
    """
    Partition zodiac windows into SI-day records — anchor-first when seasonal events supplied.

    Without seasonal_events, falls back to ingress-anchored SI-day partition for unit tests.
    """
    if seasonal_events:
        from CALENDAR.indexer.calendar.anchor_containment import build_frozen_anchor_map
        from CALENDAR.indexer.calendar.anchor_first import build_calendar_days_structural

        frozen_map = build_frozen_anchor_map(
            {"solar": (), "seasonal": seasonal_events, "lunar": ()},
            day_seconds=spec.calendar_day_seconds,
        )
        return build_calendar_days_structural(windows, frozen_map, spec)

    day_seconds = spec.calendar_day_seconds
    days: list[CalendarDayInstance] = []
    for window in windows:
        start_s = window.start.mayan_atomic_s
        end_s = window.end.mayan_atomic_s
        k = 0
        while True:
            day_start = start_s + k * day_seconds
            if day_start >= end_s:
                break
            day_end = min(start_s + (k + 1) * day_seconds, end_s)
            days.append(
                CalendarDayInstance(
                    zodiac_window_index=window.cycle_index,
                    day_ordinal=k + 1,
                    start_mayan_atomic_s=day_start,
                    end_mayan_atomic_s=day_end,
                    zodiac_sign=window.sign,
                )
            )
            k += 1
    return tuple(days)


def _lunar_quarter_spans(lunar_months: tuple[LunarCycleInstance, ...]) -> list[tuple[float, float]]:
    """Legacy span helper retained for cosmological boundary validation observability."""
    spans: list[tuple[float, float]] = []
    for lm in lunar_months:
        ordered = tuple(sorted(lm.events, key=lambda e: e.mayan_atomic_s))
        if not ordered:
            points = [lm.start_mayan_atomic_s, lm.end_mayan_atomic_s]
        else:
            points = [lm.start_mayan_atomic_s]
            for ev in ordered:
                if ev.mayan_atomic_s > points[-1]:
                    points.append(ev.mayan_atomic_s)
            if points[-1] != lm.end_mayan_atomic_s:
                points.append(lm.end_mayan_atomic_s)
        for i in range(len(points) - 1):
            spans.append((points[i], points[i + 1]))
    spans.sort(key=lambda span: span[0])
    return spans


def assign_lunar_week_structure(
    calendar_days: tuple[CalendarDayInstance, ...],
    zodiac_windows: tuple[ZodiacWindowInstance, ...],
    lunar_months: tuple[LunarCycleInstance, ...],
    phase_events: tuple[BoundaryEvent, ...],
    spec: CalendarSpecification,
) -> tuple[CalendarDayInstance, ...]:
    """
    Compatibility entry — delegates to structural layer with ephemeral frozen map.

    Production indexing uses build_calendar_structure_anchor_first.
    """
    del lunar_months
    from CALENDAR.indexer.calendar.anchor_containment import build_frozen_anchor_map

    anchor_events = {"solar": (), "seasonal": (), "lunar": phase_events}
    frozen_map = build_frozen_anchor_map(
        anchor_events,
        day_seconds=spec.calendar_day_seconds,
    )
    from CALENDAR.indexer.calendar.anchor_first import assign_lunar_weeks_structural

    return assign_lunar_weeks_structural(
        calendar_days,
        phase_events,
        spec,
        frozen_map,
    )


__all__ = [
    "build_calendar_days",
    "build_calendar_structure_anchor_first",
    "build_epoch_segment",
    "build_lunar_week_instances",
    "assign_lunar_week_structure",
    "_lunar_quarter_spans",
]
