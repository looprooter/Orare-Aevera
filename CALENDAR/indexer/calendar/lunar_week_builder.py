"""
Phase 11.9 — phase-interval lunar week construction (truth layer only).

Each lunar week is exactly one phase-anchor SI-day span through the day before
the next phase anchor. No display-width splitting, merging, or normalization.
"""

from __future__ import annotations

from collections import defaultdict
from typing import TYPE_CHECKING

from CALENDAR.indexer.calendar.anchor_map import AnchorRecord, FrozenAnchorMap
from CALENDAR.indexer.calendar.instances import CalendarDayInstance
from CALENDAR.specifier import illumination_label_for_column
from CALENDAR.indexer.dynamic.indexer import phase_label_at
from CALENDAR.events.resolver.event_definition import BoundaryEvent

if TYPE_CHECKING:
    from CALENDAR.specifier import CalendarSpecification


def _phase_label_for_position(
    *,
    position: int,
    row_phase: str | None,
    is_anchor_position: bool,
    anchor_record: AnchorRecord | None,
    phase_events: tuple[BoundaryEvent, ...],
) -> str | None:
    if is_anchor_position and anchor_record is not None:
        return anchor_record.phase_label or phase_label_at(
            phase_events, anchor_record.timestamp_mayan_atomic_s
        )
    if position == 1 and row_phase:
        return row_phase
    return illumination_label_for_column(row_phase, position)


def _assign_week_span(
    span_days: tuple[CalendarDayInstance, ...],
    lunar_week_index: int,
    *,
    assignments: dict[tuple[int, int], tuple[int, int, str | None]],
    row_phase: str | None,
    anchor_record: AnchorRecord | None,
    anchor_at_start: bool,
    phase_events: tuple[BoundaryEvent, ...],
) -> None:
    for position, day in enumerate(span_days, start=1):
        is_anchor_pos = anchor_at_start and position == 1
        label = _phase_label_for_position(
            position=position,
            row_phase=row_phase,
            is_anchor_position=is_anchor_pos,
            anchor_record=anchor_record if is_anchor_pos else None,
            phase_events=phase_events,
        )
        assignments[(day.zodiac_window_index, day.day_ordinal)] = (
            lunar_week_index,
            position,
            label,
        )


def _assign_orphan_span(
    span_days: tuple[CalendarDayInstance, ...],
    lunar_week_index: int,
    phase_events: tuple[BoundaryEvent, ...],
    assignments: dict[tuple[int, int], tuple[int, int, str | None]],
) -> int:
    """Horizon prefix/suffix days outside phase anchor spans."""
    if not span_days:
        return lunar_week_index
    mid = span_days[len(span_days) // 2].start_mayan_atomic_s
    row_phase = phase_label_at(phase_events, mid)
    _assign_week_span(
        span_days,
        lunar_week_index,
        assignments=assignments,
        row_phase=row_phase,
        anchor_record=None,
        anchor_at_start=False,
        phase_events=phase_events,
    )
    return lunar_week_index + 1


def build_lunar_week_assignments(
    calendar_days: tuple[CalendarDayInstance, ...],
    phase_events: tuple[BoundaryEvent, ...],
    spec: CalendarSpecification,
    frozen_map: FrozenAnchorMap,
) -> tuple[dict[tuple[int, int], tuple[int, int, str | None]], int]:
    """
    Phase-interval pipeline:

    1. Map each lunar phase event → SI-day interval (frozen map)
    2. Assign every SI-day in [anchor, next_anchor) to one lunar week
    3. Close week only on next phase anchor or horizon
    """
    del spec  # truth layer — week length is not specifier-capped
    sorted_days = tuple(
        sorted(
            calendar_days,
            key=lambda d: (d.start_mayan_atomic_s, d.zodiac_window_index, d.day_ordinal),
        )
    )
    day_by_start = {d.start_mayan_atomic_s: d for d in sorted_days}

    anchors = sorted(
        frozen_map.lunar_records,
        key=lambda r: r.si_day_interval_start_mayan_atomic_s,
    )

    assignments: dict[tuple[int, int], tuple[int, int, str | None]] = {}
    lunar_week_index = 0

    if not sorted_days:
        return assignments, 0

    anchor_points = [
        r
        for r in anchors
        if r.si_day_interval_start_mayan_atomic_s in day_by_start
    ]

    if anchor_points:
        first_si = anchor_points[0].si_day_interval_start_mayan_atomic_s
        prefix = tuple(d for d in sorted_days if d.start_mayan_atomic_s < first_si)
        lunar_week_index = _assign_orphan_span(
            prefix,
            lunar_week_index,
            phase_events,
            assignments,
        )

    for i, record in enumerate(anchor_points):
        anchor_si = record.si_day_interval_start_mayan_atomic_s
        next_si = (
            anchor_points[i + 1].si_day_interval_start_mayan_atomic_s
            if i + 1 < len(anchor_points)
            else float("inf")
        )
        span_days = tuple(
            d for d in sorted_days if anchor_si <= d.start_mayan_atomic_s < next_si
        )
        if not span_days:
            continue

        row_phase = record.phase_label or phase_label_at(
            phase_events, record.timestamp_mayan_atomic_s
        )
        _assign_week_span(
            span_days,
            lunar_week_index,
            assignments=assignments,
            row_phase=row_phase,
            anchor_record=record,
            anchor_at_start=True,
            phase_events=phase_events,
        )
        lunar_week_index += 1

    unassigned = [
        d
        for d in sorted_days
        if (d.zodiac_window_index, d.day_ordinal) not in assignments
    ]
    if unassigned:
        lunar_week_index = _assign_orphan_span(
            tuple(unassigned),
            lunar_week_index,
            phase_events,
            assignments,
        )

    return assignments, lunar_week_index


def week_length_histogram(
    calendar_days: tuple[CalendarDayInstance, ...],
) -> dict[int, int]:
    by_week: dict[int, int] = defaultdict(int)
    for day in calendar_days:
        if day.lunar_week_index >= 0:
            by_week[day.lunar_week_index] += 1
    hist: dict[int, int] = defaultdict(int)
    for count in by_week.values():
        hist[count] += 1
    return dict(hist)


def validate_phase_anchored_integrity(
    calendar_days: tuple[CalendarDayInstance, ...],
    frozen_map: FrozenAnchorMap,
) -> tuple[bool, list[str]]:
    """Every in-grid phase anchor SI-day is position 1 of exactly one week."""
    day_by_start = {d.start_mayan_atomic_s: d for d in calendar_days}
    violations: list[str] = []

    for record in frozen_map.lunar_records:
        day = day_by_start.get(record.si_day_interval_start_mayan_atomic_s)
        if day is None:
            continue
        if day.lunar_week_day_index != 1:
            violations.append(
                f"{record.boundary_id} si={record.si_day_interval_start_mayan_atomic_s} "
                f"not position 1 (got {day.lunar_week_day_index})"
            )

    week_anchor_starts: dict[int, float] = {}
    for day in calendar_days:
        if day.lunar_week_day_index == 1 and day.lunar_week_index >= 0:
            if day.lunar_week_index in week_anchor_starts:
                violations.append(
                    f"week {day.lunar_week_index} has multiple position-1 days"
                )
            week_anchor_starts[day.lunar_week_index] = day.start_mayan_atomic_s

    return not violations, violations


def validate_forbidden_coupling(source: str | None = None) -> tuple[bool, list[str]]:
    """Fail if lunar_week_builder uses zodiac segmentation or display lattice splitting."""
    from pathlib import Path

    forbidden = (
        "_segment_by_zodiac",
        "plan_week_lengths",
        "next_week_chunk_size",
        "_chunk_span_length",
        "max_cols",
    )
    path = Path(__file__)
    scan_text = path.read_text(encoding="utf-8").split("def validate_forbidden_coupling", 1)[0]
    hits: list[str] = []
    for i, line in enumerate(scan_text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        lower = line.lower()
        for tok in forbidden:
            if tok in lower:
                hits.append(f"{tok}:L{i}")
    return not hits, hits
