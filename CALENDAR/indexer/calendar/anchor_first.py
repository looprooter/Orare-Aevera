"""
Anchor-first calendar construction — Phase 11.3 structural layer.

Anchor resolution lives in anchor_containment.py (immutable).
This module builds zodiac months and lunar weeks from a frozen AnchorMap only.
"""

from __future__ import annotations

from collections import defaultdict

from CALENDAR.indexer.calendar.anchor_containment import (
    next_zodiac_sign,
    seasonal_anchor_start_in_window,
    seasonal_si_start_in_span,
    si_day_start,
)
from CALENDAR.indexer.calendar.anchor_map import AnchorRecord, FrozenAnchorMap
from CALENDAR.indexer.calendar.instances import CalendarDayInstance, LunarWeekInstance
from CALENDAR.specifier import (
    CalendarSpecification,
    SEASONAL_DAY_ONE_ANCHORS,
    illumination_label_for_column,
)
from CALENDAR.indexer.dynamic.instances import ZodiacWindowInstance
from CALENDAR.indexer.dynamic.indexer import phase_label_at
from CALENDAR.events.resolver.event_definition import BoundaryEvent


def _day_key(day: CalendarDayInstance) -> tuple[int, int]:
    return (day.zodiac_window_index, day.day_ordinal)


def anchor_events_from_graphs(
    event_graphs: dict[str, tuple[BoundaryEvent, ...]],
) -> dict[str, tuple[BoundaryEvent, ...]]:
    """Step 1 — collect primary anchor event streams."""
    return {
        "solar": event_graphs.get("solar_zodiac", ()),
        "seasonal": event_graphs.get("seasonal", ()),
        "lunar": event_graphs.get("lunar_phase", ()),
    }


def _calendar_end_for_window(
    window: ZodiacWindowInstance,
    windows: tuple[ZodiacWindowInstance, ...],
    window_index: int,
    frozen_map: FrozenAnchorMap,
    day_seconds: float,
    cal_start: float,
) -> float:
    end = window.end.mayan_atomic_s
    if window_index + 1 >= len(windows):
        next_sign = next_zodiac_sign(window.sign)
        trailing_si = seasonal_si_start_in_span(
            frozen_map,
            next_sign,
            cal_start,
            end,
        )
        if trailing_si is not None:
            return trailing_si if trailing_si < end else end
        return end
    next_window = windows[window_index + 1]
    next_start = seasonal_anchor_start_in_window(
        frozen_map,
        sign=next_window.sign,
        window_start=window.start.mayan_atomic_s,
        window_end=next_window.end.mayan_atomic_s,
        ingress_timestamp=next_window.start.mayan_atomic_s,
        day_seconds=day_seconds,
    )
    return next_start if next_start < end else end


def build_calendar_days_structural(
    windows: tuple[ZodiacWindowInstance, ...],
    frozen_map: FrozenAnchorMap,
    spec: CalendarSpecification,
) -> tuple[CalendarDayInstance, ...]:
    """Step 4 — SI-day grid from frozen anchors (structural layer only)."""
    day_seconds = spec.calendar_day_seconds
    days: list[CalendarDayInstance] = []

    for index, window in enumerate(windows):
        cal_start = seasonal_anchor_start_in_window(
            frozen_map,
            sign=window.sign,
            window_start=window.start.mayan_atomic_s,
            window_end=window.end.mayan_atomic_s,
            ingress_timestamp=window.start.mayan_atomic_s,
            day_seconds=day_seconds,
        )
        cal_end = _calendar_end_for_window(
            window, windows, index, frozen_map, day_seconds, cal_start
        )
        if cal_start >= cal_end:
            continue

        k = 0
        while True:
            day_start = cal_start + k * day_seconds
            if day_start >= cal_end:
                break
            day_end = day_start + day_seconds
            if day_end > cal_end:
                day_end = cal_end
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

        if index + 1 >= len(windows):
            next_sign = next_zodiac_sign(window.sign)
            trailing_si = seasonal_si_start_in_span(
                frozen_map,
                next_sign,
                cal_start,
                window.end.mayan_atomic_s,
            )
            if trailing_si is not None and trailing_si < window.end.mayan_atomic_s:
                trailing_end = window.end.mayan_atomic_s
                k = 0
                while True:
                    day_start = trailing_si + k * day_seconds
                    if day_start >= trailing_end:
                        break
                    day_end = day_start + day_seconds
                    if day_end > trailing_end:
                        day_end = trailing_end
                    days.append(
                        CalendarDayInstance(
                            zodiac_window_index=window.cycle_index + 1,
                            day_ordinal=k + 1,
                            start_mayan_atomic_s=day_start,
                            end_mayan_atomic_s=day_end,
                            zodiac_sign=next_sign,
                        )
                    )
                    k += 1

    return tuple(days)


def _day_at_si_start(
    days: tuple[CalendarDayInstance, ...],
    si_start: float,
) -> CalendarDayInstance | None:
    for day in days:
        if day.start_mayan_atomic_s == si_start:
            return day
    return None


def _find_day_containing(
    days: tuple[CalendarDayInstance, ...],
    timestamp: float,
) -> CalendarDayInstance | None:
    for day in days:
        if day.start_mayan_atomic_s <= timestamp < day.end_mayan_atomic_s:
            return day
    return None


def assign_lunar_weeks_structural(
    calendar_days: tuple[CalendarDayInstance, ...],
    phase_events: tuple[BoundaryEvent, ...],
    spec: CalendarSpecification,
    frozen_map: FrozenAnchorMap,
) -> tuple[CalendarDayInstance, ...]:
    """
    Step 4 — phase-interval lunar weeks from frozen phase SI-day anchors (truth only).
    """
    from CALENDAR.indexer.calendar.lunar_week_builder import build_lunar_week_assignments

    assignments, _ = build_lunar_week_assignments(
        calendar_days,
        phase_events,
        spec,
        frozen_map,
    )

    enriched: dict[tuple[int, int], CalendarDayInstance] = {}
    for day in calendar_days:
        key = _day_key(day)
        if key in assignments:
            week_index, position, label = assignments[key]
            enriched[key] = CalendarDayInstance(
                zodiac_window_index=day.zodiac_window_index,
                day_ordinal=day.day_ordinal,
                start_mayan_atomic_s=day.start_mayan_atomic_s,
                end_mayan_atomic_s=day.end_mayan_atomic_s,
                zodiac_sign=day.zodiac_sign,
                lunar_week_index=week_index,
                lunar_week_day_index=position,
                lunar_phase_label=label,
            )

    result: list[CalendarDayInstance] = []
    for day in calendar_days:
        key = _day_key(day)
        result.append(enriched[key] if key in enriched else day)
    return tuple(result)


def build_lunar_week_instances(
    calendar_days: tuple[CalendarDayInstance, ...],
) -> tuple[LunarWeekInstance, ...]:
    by_week: dict[int, list[CalendarDayInstance]] = defaultdict(list)
    for day in calendar_days:
        if day.lunar_week_index >= 0:
            by_week[day.lunar_week_index].append(day)

    weeks: list[LunarWeekInstance] = []
    for lunar_week_index in sorted(by_week.keys()):
        days = sorted(by_week[lunar_week_index], key=lambda d: d.lunar_week_day_index)
        if not days:
            continue
        anchor = days[0].lunar_phase_label if days[0].lunar_week_day_index == 1 else None
        weeks.append(
            LunarWeekInstance(
                lunar_week_index=lunar_week_index,
                anchor_phase_label=anchor,
                segment_start_mayan_atomic_s=days[0].start_mayan_atomic_s,
                segment_end_mayan_atomic_s=days[-1].end_mayan_atomic_s,
                day_keys=tuple(_day_key(d) for d in days),
            )
        )
    return tuple(weeks)


def measure_structural_compliance(
    calendar_days: tuple[CalendarDayInstance, ...],
    frozen_map: FrozenAnchorMap,
) -> dict[str, float]:
    """Post-structure ALIGN-2 / ALIGN-3 measurement (drift observation only)."""
    sign_by_boundary = {v: k for k, v in SEASONAL_DAY_ONE_ANCHORS.items()}
    day_by_start = {d.start_mayan_atomic_s: d for d in calendar_days}

    seasonal_checked = len(frozen_map.seasonal_records)
    seasonal_passed = 0
    for record in frozen_map.seasonal_records:
        expected_sign = sign_by_boundary.get(record.boundary_id)
        day = day_by_start.get(record.si_day_interval_start_mayan_atomic_s)
        if (
            day is not None
            and day.day_ordinal == 1
            and expected_sign is not None
            and day.zodiac_sign.lower() == expected_sign
        ):
            seasonal_passed += 1

    lunar_checked = len(frozen_map.lunar_records)
    lunar_passed = 0
    for record in frozen_map.lunar_records:
        day = day_by_start.get(record.si_day_interval_start_mayan_atomic_s)
        if day is not None and day.lunar_week_day_index == 1:
            lunar_passed += 1

    return {
        "seasonal_anchor_compliance": (
            seasonal_passed / seasonal_checked if seasonal_checked else 1.0
        ),
        "lunar_anchor_compliance": (
            lunar_passed / lunar_checked if lunar_checked else 1.0
        ),
    }


def build_calendar_structure_anchor_first(
    windows: tuple[ZodiacWindowInstance, ...],
    event_graphs: dict[str, tuple[BoundaryEvent, ...]],
    spec: CalendarSpecification,
) -> tuple[tuple[CalendarDayInstance, ...], tuple[LunarWeekInstance, ...], FrozenAnchorMap]:
    """
    Full pipeline — containment anchor layer then structural optimization layer.

    AnchorMap is frozen before any structural mutation.
    """
    from CALENDAR.indexer.calendar.anchor_containment import (
        build_frozen_anchor_map,
        validate_anchor_containment,
    )

    anchor_events = anchor_events_from_graphs(event_graphs)
    frozen_map = build_frozen_anchor_map(
        anchor_events,
        day_seconds=spec.calendar_day_seconds,
    )
    validate_anchor_containment(frozen_map, day_seconds=spec.calendar_day_seconds)

    calendar_days = build_calendar_days_structural(windows, frozen_map, spec)
    calendar_days = assign_lunar_weeks_structural(
        calendar_days,
        anchor_events["lunar"],
        spec,
        frozen_map,
    )
    lunar_weeks = build_lunar_week_instances(calendar_days)
    return calendar_days, lunar_weeks, frozen_map


# Backward-compatible alias for Phase 11.2 tests
assign_lunar_weeks_anchor_first = assign_lunar_weeks_structural
build_calendar_days_anchor_first = build_calendar_days_structural
