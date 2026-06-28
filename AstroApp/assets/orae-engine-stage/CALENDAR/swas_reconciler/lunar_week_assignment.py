"""
SWAS v1 — Synthesizer Week Assignment Spec (Phase 11.13).

Nearest-phase-anchor partition of SI-day space. No accumulation, no next-anchor cutoff.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from CALENDAR.indexer.calendar.instances import CalendarDayInstance
from CALENDAR.specifier.ALIGNMENT_SPECIFIER.alignment_rules import (
    LUNAR_WEEK_ANCHOR_BOUNDARY_IDS,
)
from CALENDAR.events.resolver.event_definition import BoundaryEvent

if TYPE_CHECKING:
    from collections.abc import Mapping

_EPS = 1e-12


@dataclass(frozen=True)
class PhaseAnchor:
    """One quarter-phase anchor from EVENT_GRAPH."""

    boundary_id: str
    timestamp_mayan_atomic_s: float
    phase_label: str | None = None

    @property
    def anchor_id(self) -> str:
        return f"{self.boundary_id}:{self.timestamp_mayan_atomic_s:.6f}"


@dataclass(frozen=True)
class SiDayAssignment:
    day_key: tuple[int, int]
    anchor: PhaseAnchor
    center_mayan_atomic_s: float
    distance_s: float
    tie_break_applied: bool


@dataclass(frozen=True)
class SwasAssignmentDiagnostics:
    week_length_histogram: dict[int, int]
    assignment_distances_s: tuple[float, ...]
    tie_break_count: int
    total_si_days: int


def si_day_center(day: CalendarDayInstance) -> float:
    return (day.start_mayan_atomic_s + day.end_mayan_atomic_s) * 0.5


def _day_key(day: CalendarDayInstance) -> tuple[int, int]:
    return (day.zodiac_window_index, day.day_ordinal)


def phase_anchors_from_event_graphs(
    event_graphs: Mapping[str, tuple[BoundaryEvent, ...]],
) -> tuple[PhaseAnchor, ...]:
    lunar = event_graphs.get("lunar_phase", ())
    anchors: list[PhaseAnchor] = []
    for event in lunar:
        if event.boundary_id not in LUNAR_WEEK_ANCHOR_BOUNDARY_IDS:
            continue
        anchors.append(
            PhaseAnchor(
                boundary_id=event.boundary_id,
                timestamp_mayan_atomic_s=event.mayan_atomic_s,
                phase_label=_phase_label_for_boundary(event.boundary_id),
            )
        )
    return tuple(sorted(anchors, key=lambda a: a.timestamp_mayan_atomic_s))


def _phase_label_for_boundary(boundary_id: str) -> str | None:
    labels = {
        "new_moon": "New Moon",
        "first_quarter": "First Quarter",
        "full_moon": "Full Moon",
        "last_quarter": "Last Quarter",
    }
    return labels.get(boundary_id)


def nearest_phase_anchor(
    center_mayan_atomic_s: float,
    anchors: tuple[PhaseAnchor, ...],
) -> tuple[PhaseAnchor, float, bool]:
    """
    argmin |center - A_i|; ties resolved by earlier anchor timestamp.
    """
    if not anchors:
        raise ValueError("SWAS requires at least one phase anchor")

    best = anchors[0]
    best_dist = abs(center_mayan_atomic_s - best.timestamp_mayan_atomic_s)
    tie_break = False

    for anchor in anchors[1:]:
        dist = abs(center_mayan_atomic_s - anchor.timestamp_mayan_atomic_s)
        if dist < best_dist - _EPS:
            best = anchor
            best_dist = dist
            tie_break = False
        elif dist <= best_dist + _EPS:
            if anchor.timestamp_mayan_atomic_s < best.timestamp_mayan_atomic_s:
                best = anchor
                best_dist = dist
                tie_break = True
            elif abs(dist - best_dist) <= _EPS:
                tie_break = True

    return best, best_dist, tie_break


def assign_si_days_nearest_anchor(
    calendar_days: tuple[CalendarDayInstance, ...],
    event_graphs: Mapping[str, tuple[BoundaryEvent, ...]],
) -> tuple[dict[tuple[int, int], SiDayAssignment], SwasAssignmentDiagnostics]:
    """
    Partition SI-days by nearest phase anchor — pure, stateless, deterministic.
    """
    anchors = phase_anchors_from_event_graphs(event_graphs)
    assignments: dict[tuple[int, int], SiDayAssignment] = {}
    distances: list[float] = []
    tie_breaks = 0

    for day in calendar_days:
        center = si_day_center(day)
        anchor, dist, tied = nearest_phase_anchor(center, anchors)
        if tied:
            tie_breaks += 1
        key = _day_key(day)
        assignments[key] = SiDayAssignment(
            day_key=key,
            anchor=anchor,
            center_mayan_atomic_s=center,
            distance_s=dist,
            tie_break_applied=tied,
        )
        distances.append(dist)

    by_anchor: dict[str, list[CalendarDayInstance]] = {}
    day_by_key = {_day_key(d): d for d in calendar_days}
    for key, assignment in assignments.items():
        by_anchor.setdefault(assignment.anchor.anchor_id, []).append(day_by_key[key])

    hist: dict[int, int] = {}
    for members in by_anchor.values():
        length = len(members)
        hist[length] = hist.get(length, 0) + 1

    diagnostics = SwasAssignmentDiagnostics(
        week_length_histogram=hist,
        assignment_distances_s=tuple(distances),
        tie_break_count=tie_breaks,
        total_si_days=len(calendar_days),
    )
    return assignments, diagnostics


def reconstruct_assignment_from_geometry(
    day: CalendarDayInstance,
    anchors: tuple[PhaseAnchor, ...],
) -> PhaseAnchor:
    """Aevaran helper — expected anchor from midpoint + graph timestamps only."""
    anchor, _, _ = nearest_phase_anchor(si_day_center(day), anchors)
    return anchor
