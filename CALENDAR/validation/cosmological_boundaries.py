"""Cosmological boundary integrity — validate indexer alignment to event graphs."""

from __future__ import annotations

from CALENDAR.indexer.calendar.instances import CalendarRegistry
from CALENDAR.indexer.calendar.lookup import calendar_days_for_window
from CALENDAR.indexer.calendar.structure import _lunar_quarter_spans
from CALENDAR.specifier import LUNAR_WEEK_ANCHOR_PHASES
from CALENDAR.indexer.dynamic.instances import DynamicCycleRegistry
from CALENDAR.indexer.dynamic.indexer import phase_label_at
from CALENDAR.events.resolver.event_definition import BoundaryEvent

BOUNDARY_TOLERANCE_S = 86400.0


class CosmologicalBoundaryError(ValueError):
    """Raised when indexed structure drifts from graph boundary events."""


def _nearest_event_delta(
    timestamp: float,
    events: tuple[BoundaryEvent, ...],
) -> float:
    if not events:
        return float("inf")
    return min(abs(e.mayan_atomic_s - timestamp) for e in events)


def _anchor_events_by_label(
    lunar: tuple[BoundaryEvent, ...],
) -> dict[str, tuple[BoundaryEvent, ...]]:
    buckets: dict[str, list[BoundaryEvent]] = {label: [] for label in LUNAR_WEEK_ANCHOR_PHASES}
    for event in lunar:
        label = phase_label_at(lunar, event.mayan_atomic_s)
        if label in buckets:
            buckets[label].append(event)
    return {label: tuple(events) for label, events in buckets.items()}


def validate_zodiac_window_boundaries(
    dynamic_registry: DynamicCycleRegistry,
    calendar_registry: CalendarRegistry,
    event_graphs: dict[str, tuple[BoundaryEvent, ...]],
) -> None:
    """Rule D — zodiac window bounds align to solar_zodiac ingress within tolerance."""
    ingresses = event_graphs.get("solar_zodiac", ())
    violations: list[str] = []

    for i, window in enumerate(dynamic_registry.zodiac_windows):
        ingress_t = window.start.mayan_atomic_s
        if i < len(ingresses):
            delta = abs(ingresses[i].mayan_atomic_s - ingress_t)
            if delta > BOUNDARY_TOLERANCE_S:
                violations.append(
                    f"zodiac window {i}: ingress delta {delta}s exceeds {BOUNDARY_TOLERANCE_S}s"
                )

        days = calendar_days_for_window(calendar_registry, i)
        if days:
            first_start = min(d.start_mayan_atomic_s for d in days)
            delta = abs(first_start - ingress_t)
            if delta > BOUNDARY_TOLERANCE_S:
                violations.append(
                    f"zodiac window {i}: first calendar day start delta {delta}s from ingress"
                )

    if violations:
        raise CosmologicalBoundaryError(
            f"zodiac boundary violations ({len(violations)}): {violations[0]}"
        )


def validate_lunar_week_boundaries(
    dynamic_registry: DynamicCycleRegistry,
    calendar_registry: CalendarRegistry,
    event_graphs: dict[str, tuple[BoundaryEvent, ...]],
) -> None:
    """
    Rule D — lunar quarter span boundaries and column-1 labels align to graph anchors.

    Span starts are graph event timestamps from indexer quarter spans.
    Column-1 labels must be quarter anchors (illumination map handles cols 2–8).
    """
    lunar = event_graphs.get("lunar_phase", ())
    by_label = _anchor_events_by_label(lunar)
    violations: list[str] = []

    for span_start, _span_end in _lunar_quarter_spans(dynamic_registry.lunar_months):
        label = phase_label_at(lunar, span_start)
        if label not in LUNAR_WEEK_ANCHOR_PHASES:
            continue
        delta = _nearest_event_delta(span_start, by_label.get(label, ()))
        if delta > BOUNDARY_TOLERANCE_S:
            violations.append(
                f"lunar quarter span at {span_start}: anchor {label!r} "
                f"delta {delta}s from graph event"
            )

    for day in calendar_registry.calendar_days:
        if day.lunar_week_index < 0 or day.lunar_week_day_index != 1:
            continue
        if day.lunar_phase_label and day.lunar_phase_label not in LUNAR_WEEK_ANCHOR_PHASES:
            violations.append(
                f"column 1 ({day.zodiac_window_index},{day.day_ordinal}): "
                f"non-anchor label {day.lunar_phase_label!r}"
            )

    if violations:
        raise CosmologicalBoundaryError(
            f"lunar week boundary violations ({len(violations)}): {violations[0]}"
        )


def validate_cosmological_boundaries(
    dynamic_registry: DynamicCycleRegistry,
    calendar_registry: CalendarRegistry,
    event_graphs: dict[str, tuple[BoundaryEvent, ...]],
) -> None:
    validate_zodiac_window_boundaries(dynamic_registry, calendar_registry, event_graphs)
    validate_lunar_week_boundaries(dynamic_registry, calendar_registry, event_graphs)
