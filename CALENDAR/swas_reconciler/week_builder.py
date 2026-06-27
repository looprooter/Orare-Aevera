"""
SWAS v1 week formation — group SI-days by assigned anchor, order by time.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import TYPE_CHECKING

from CALENDAR.indexer.calendar.instances import CalendarDayInstance
from CALENDAR.swas_reconciler.lunar_week_assignment import (
    SiDayAssignment,
    SwasAssignmentDiagnostics,
    assign_si_days_nearest_anchor,
    phase_anchors_from_event_graphs,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from CALENDAR.events.resolver.event_definition import BoundaryEvent


def _day_key(day: CalendarDayInstance) -> tuple[int, int]:
    return (day.zodiac_window_index, day.day_ordinal)


@dataclass(frozen=True)
class LunarWeek:
    """Synthesizer lunar week — SWAS partition output."""

    week_id: int
    anchor_id: str
    anchor_boundary_id: str
    anchor_timestamp_mayan_atomic_s: float
    si_day_members: tuple[CalendarDayInstance, ...]
    start_timestamp: float
    end_timestamp: float

    @property
    def length(self) -> int:
        return len(self.si_day_members)


@dataclass(frozen=True)
class SwasWeekModel:
    """Full SWAS assignment + week grouping for synthesizer consumers."""

    weeks: tuple[LunarWeek, ...]
    assignments: dict[tuple[int, int], SiDayAssignment]
    diagnostics: SwasAssignmentDiagnostics
    day_to_week_id: dict[tuple[int, int], int]
    day_positions: dict[tuple[int, int], int]


def _build_swas_v1_week_model(
    calendar_days: tuple[CalendarDayInstance, ...],
    event_graphs: Mapping[str, tuple[BoundaryEvent, ...]],
) -> SwasWeekModel:
    """Raw SWAS v1 Voronoi partition — no boundary optimization."""
    assignments, diagnostics = assign_si_days_nearest_anchor(calendar_days, event_graphs)
    day_by_key = {_day_key(d): d for d in calendar_days}

    by_anchor: dict[str, list[CalendarDayInstance]] = defaultdict(list)
    anchor_meta: dict[str, SiDayAssignment] = {}
    for key, assignment in assignments.items():
        by_anchor[assignment.anchor.anchor_id].append(day_by_key[key])
        anchor_meta[assignment.anchor.anchor_id] = assignment

    ordered_anchor_ids = sorted(
        by_anchor.keys(),
        key=lambda aid: min(d.start_mayan_atomic_s for d in by_anchor[aid]),
    )

    weeks: list[LunarWeek] = []
    day_to_week_id: dict[tuple[int, int], int] = {}
    day_positions: dict[tuple[int, int], int] = {}

    for week_id, anchor_id in enumerate(ordered_anchor_ids):
        members = tuple(sorted(by_anchor[anchor_id], key=lambda d: d.start_mayan_atomic_s))
        anchor = anchor_meta[anchor_id].anchor
        for position, day in enumerate(members, start=1):
            key = _day_key(day)
            day_to_week_id[key] = week_id
            day_positions[key] = position
        weeks.append(
            LunarWeek(
                week_id=week_id,
                anchor_id=anchor_id,
                anchor_boundary_id=anchor.boundary_id,
                anchor_timestamp_mayan_atomic_s=anchor.timestamp_mayan_atomic_s,
                si_day_members=members,
                start_timestamp=members[0].start_mayan_atomic_s,
                end_timestamp=members[-1].end_mayan_atomic_s,
            )
        )

    return SwasWeekModel(
        weeks=tuple(weeks),
        assignments=assignments,
        diagnostics=diagnostics,
        day_to_week_id=day_to_week_id,
        day_positions=day_positions,
    )


def build_swas_week_model(
    calendar_days: tuple[CalendarDayInstance, ...],
    event_graphs: Mapping[str, tuple[BoundaryEvent, ...]],
    *,
    apply_boundary_optimizer: bool = True,
) -> SwasWeekModel:
    """
    SWAS pipeline: v1 nearest-anchor partition → optional v2 boundary reconciler.
    """
    v1 = _build_swas_v1_week_model(calendar_days, event_graphs)
    if not apply_boundary_optimizer:
        return v1

    from CALENDAR.swas_reconciler.v2_reconciler import apply_swas_v2_reconciliation

    reconciled, _ = apply_swas_v2_reconciliation(v1)
    return reconciled


def swas_week_for_day(
    model: SwasWeekModel,
    day: CalendarDayInstance,
) -> int | None:
    return model.day_to_week_id.get(_day_key(day))


def swas_position_for_day(
    model: SwasWeekModel,
    day: CalendarDayInstance,
) -> int | None:
    return model.day_positions.get(_day_key(day))
