"""
SWAS v2 — boundary ownership optimizer (synthesizer post-pass only).

Post-processes SWAS v1 Voronoi clusters by shifting ownership at adjacent
boundaries. Does not modify EVENT_GRAPH, INDEXER, or SWAS v1 assignment geometry.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from CALENDAR.indexer.calendar.instances import CalendarDayInstance
from CALENDAR.swas_reconciler.lunar_week_assignment import SiDayAssignment
from CALENDAR.swas_reconciler.week_builder import LunarWeek, SwasWeekModel

if TYPE_CHECKING:
    from collections.abc import Mapping

    from CALENDAR.events.resolver.event_definition import BoundaryEvent

HORIZON_EDGE_LABEL = "HORIZON_EDGE_CLUSTER"
PREFERRED_MIN = 7
PREFERRED_MAX = 8
ALLOWED_SHORT = 6
FORBIDDEN_MAX = 8

W_CONTINUITY = 3.0
W_BOUNDARY = 2.0
W_SIZE = 1.0


def _day_key(day: CalendarDayInstance) -> tuple[int, int]:
    return (day.zodiac_window_index, day.day_ordinal)


@dataclass
class _Cluster:
    anchor_id: str
    anchor_boundary_id: str
    anchor_timestamp_mayan_atomic_s: float
    days: list[CalendarDayInstance] = field(default_factory=list)
    distances: list[float] = field(default_factory=list)
    horizon_flag: bool = False
    label: str | None = None

    @property
    def length(self) -> int:
        return len(self.days)

    def copy(self) -> _Cluster:
        return _Cluster(
            anchor_id=self.anchor_id,
            anchor_boundary_id=self.anchor_boundary_id,
            anchor_timestamp_mayan_atomic_s=self.anchor_timestamp_mayan_atomic_s,
            days=list(self.days),
            distances=list(self.distances),
            horizon_flag=self.horizon_flag,
            label=self.label,
        )


@dataclass(frozen=True)
class OptimizedWeek:
    """SWAS v2 optimized week — same contract as LunarWeek with optional label."""

    week_id: int
    anchor_id: str
    anchor_boundary_id: str
    anchor_timestamp_mayan_atomic_s: float
    si_day_members: tuple[CalendarDayInstance, ...]
    anchor_distances: tuple[float, ...]
    start_timestamp: float
    end_timestamp: float
    horizon_flag: bool = False
    cluster_label: str | None = None

    @property
    def length(self) -> int:
        return len(self.si_day_members)


@dataclass(frozen=True)
class SwasV2Diagnostics:
    singleton_merges: int
    oversize_splits: int
    six_day_normalizations: int
    horizon_clusters: int
    week_length_histogram: dict[int, int]


def boundary_cost(distance_left: float, distance_right: float) -> float:
    return abs(distance_left - distance_right)


def size_penalty(length: int) -> float:
    if PREFERRED_MIN <= length <= PREFERRED_MAX:
        return 0.0
    if length < ALLOWED_SHORT:
        return 15.0 + (ALLOWED_SHORT - length) * 5.0
    if length == ALLOWED_SHORT:
        return 2.0
    if length == 1:
        return 50.0
    if length > FORBIDDEN_MAX:
        return 20.0 + (length - FORBIDDEN_MAX) * 8.0
    return 1.0


def _inter_boundary_cost(left: _Cluster, right: _Cluster) -> float:
    if not left.days or not right.days:
        return 0.0
    return boundary_cost(left.distances[-1], right.distances[0])


def _cluster_stability(cluster: _Cluster) -> float:
    score = W_SIZE * size_penalty(cluster.length)
    if cluster.length >= 2:
        score += W_CONTINUITY * boundary_cost(
            cluster.distances[0], cluster.distances[-1]
        ) / max(cluster.length, 1)
    return score


def _total_stability(clusters: list[_Cluster]) -> float:
    total = sum(_cluster_stability(c) for c in clusters)
    for i in range(len(clusters) - 1):
        total += W_BOUNDARY * _inter_boundary_cost(clusters[i], clusters[i + 1])
    return total


def _horizon_bounds(
    calendar_days: tuple[CalendarDayInstance, ...],
    event_graphs: Mapping[str, tuple[BoundaryEvent, ...]] | None,
) -> tuple[float, float]:
    if event_graphs:
        try:
            from CALENDAR.events.graphs.horizon import (
                HORIZON_END_MAYAN_ATOMIC_S,
                HORIZON_START_MAYAN_ATOMIC_S,
            )

            return HORIZON_START_MAYAN_ATOMIC_S, HORIZON_END_MAYAN_ATOMIC_S
        except ImportError:
            pass
    if not calendar_days:
        return 0.0, 0.0
    return (
        min(d.start_mayan_atomic_s for d in calendar_days),
        max(d.end_mayan_atomic_s for d in calendar_days),
    )


def _cluster_touches_horizon(
    cluster: _Cluster,
    horizon_start: float,
    horizon_end: float,
    *,
    tolerance_s: float = 1.0,
) -> bool:
    if not cluster.days:
        return False
    first = cluster.days[0]
    last = cluster.days[-1]
    return (
        first.start_mayan_atomic_s <= horizon_start + tolerance_s
        or last.end_mayan_atomic_s >= horizon_end - tolerance_s
    )


def _v1_to_clusters(
    v1_model: SwasWeekModel,
    calendar_days: tuple[CalendarDayInstance, ...],
    event_graphs: Mapping[str, tuple[BoundaryEvent, ...]] | None,
) -> list[_Cluster]:
    horizon_start, horizon_end = _horizon_bounds(calendar_days, event_graphs)
    clusters: list[_Cluster] = []
    for week in sorted(v1_model.weeks, key=lambda w: w.start_timestamp):
        distances = [
            v1_model.assignments[_day_key(d)].distance_s for d in week.si_day_members
        ]
        cluster = _Cluster(
            anchor_id=week.anchor_id,
            anchor_boundary_id=week.anchor_boundary_id,
            anchor_timestamp_mayan_atomic_s=week.anchor_timestamp_mayan_atomic_s,
            days=list(week.si_day_members),
            distances=distances,
        )
        if _cluster_touches_horizon(cluster, horizon_start, horizon_end):
            cluster.horizon_flag = True
            cluster.label = HORIZON_EDGE_LABEL
        clusters.append(cluster)
    return clusters


def _merge_small_cluster(clusters: list[_Cluster], index: int, *, max_length: int) -> bool:
    cluster = clusters[index]
    if cluster.horizon_flag or cluster.length > max_length:
        return False

    candidates: list[tuple[float, int, str, bool]] = []
    if index > 0 and not clusters[index - 1].horizon_flag:
        left = clusters[index - 1]
        combined = left.length + 1
        cost = (
            W_BOUNDARY
            * boundary_cost(left.distances[-1], cluster.distances[0])
            + W_SIZE * size_penalty(combined)
        )
        candidates.append((cost, index - 1, "left", combined <= FORBIDDEN_MAX))
    if index + 1 < len(clusters) and not clusters[index + 1].horizon_flag:
        right = clusters[index + 1]
        combined = right.length + 1
        cost = (
            W_BOUNDARY
            * boundary_cost(cluster.distances[0], right.distances[0])
            + W_SIZE * size_penalty(combined)
        )
        candidates.append((cost, index + 1, "right", combined <= FORBIDDEN_MAX))

    if not candidates:
        return False

    in_capacity = [c for c in candidates if c[3]]
    pool = in_capacity if in_capacity else candidates
    _, target_idx, side, _ = min(pool, key=lambda item: (item[0], item[1]))

    if side == "left":
        target = clusters[target_idx]
        target.days.extend(cluster.days)
        target.distances.extend(cluster.distances)
        clusters.pop(index)
        if target.length > FORBIDDEN_MAX:
            _split_oversized(clusters, target_idx)
    else:
        target = clusters[target_idx]
        target.days = cluster.days + target.days
        target.distances = cluster.distances + target.distances
        clusters.pop(index)
        if target.length > FORBIDDEN_MAX:
            _split_oversized(clusters, target_idx)

    return True


def _merge_singleton(clusters: list[_Cluster], index: int) -> bool:
    return _merge_small_cluster(clusters, index, max_length=1)


def _split_oversized(clusters: list[_Cluster], index: int) -> bool:
    cluster = clusters[index]
    if cluster.horizon_flag or cluster.length <= FORBIDDEN_MAX:
        return False

    best: tuple[float, int] | None = None
    for split_at in range(1, cluster.length):
        left_len = split_at
        right_len = cluster.length - split_at
        if left_len > FORBIDDEN_MAX or right_len > FORBIDDEN_MAX:
            continue
        if left_len < ALLOWED_SHORT or right_len < ALLOWED_SHORT:
            continue
        cost = (
            W_BOUNDARY
            * boundary_cost(
                cluster.distances[split_at - 1],
                cluster.distances[split_at],
            )
            + W_SIZE * (size_penalty(left_len) + size_penalty(right_len))
        )
        if best is None or cost < best[0]:
            best = (cost, split_at)

    if best is None:
        split_at = cluster.length // 2
        if split_at > FORBIDDEN_MAX or cluster.length - split_at > FORBIDDEN_MAX:
            return False
    else:
        _, split_at = best
    right_cluster = _Cluster(
        anchor_id=cluster.anchor_id,
        anchor_boundary_id=cluster.anchor_boundary_id,
        anchor_timestamp_mayan_atomic_s=cluster.anchor_timestamp_mayan_atomic_s,
        days=cluster.days[split_at:],
        distances=cluster.distances[split_at:],
        horizon_flag=cluster.horizon_flag,
        label=cluster.label,
    )
    cluster.days = cluster.days[:split_at]
    cluster.distances = cluster.distances[:split_at]
    clusters.insert(index + 1, right_cluster)
    return True


def _normalize_six_day(clusters: list[_Cluster], index: int) -> bool:
    cluster = clusters[index]
    if cluster.horizon_flag or cluster.length != ALLOWED_SHORT:
        return False

    moves: list[tuple[float, str]] = []

    if index > 0 and not clusters[index - 1].horizon_flag:
        left = clusters[index - 1]
        if left.length > ALLOWED_SHORT and cluster.length < FORBIDDEN_MAX:
            trial = [c.copy() for c in clusters]
            moving_day = trial[index - 1].days.pop()
            moving_dist = trial[index - 1].distances.pop()
            trial[index].days.insert(0, moving_day)
            trial[index].distances.insert(0, moving_dist)
            delta = _total_stability(trial) - _total_stability(clusters)
            if delta < -1e-9:
                moves.append((delta, "from_left"))

    if index + 1 < len(clusters) and not clusters[index + 1].horizon_flag:
        right = clusters[index + 1]
        if right.length > ALLOWED_SHORT and cluster.length < FORBIDDEN_MAX:
            trial = [c.copy() for c in clusters]
            moving_day = trial[index + 1].days.pop(0)
            moving_dist = trial[index + 1].distances.pop(0)
            trial[index].days.append(moving_day)
            trial[index].distances.append(moving_dist)
            delta = _total_stability(trial) - _total_stability(clusters)
            if delta < -1e-9:
                moves.append((delta, "from_right"))

    if not moves:
        return False

    _, direction = min(moves, key=lambda item: item[0])
    if direction == "from_left":
        left = clusters[index - 1]
        moving_day = left.days.pop()
        moving_dist = left.distances.pop()
        cluster.days.insert(0, moving_day)
        cluster.distances.insert(0, moving_dist)
    else:
        right = clusters[index + 1]
        moving_day = right.days.pop(0)
        moving_dist = right.distances.pop(0)
        cluster.days.append(moving_day)
        cluster.distances.append(moving_dist)
    return True


def _optimize_clusters(clusters: list[_Cluster]) -> SwasV2Diagnostics:
    singleton_merges = 0
    oversize_splits = 0
    six_day_normalizations = 0
    changed = True
    max_passes = max(100, len(clusters) * 8)
    passes = 0
    while changed and passes < max_passes:
        passes += 1
        changed = False
        for i in sorted(range(len(clusters)), reverse=True):
            if _merge_singleton(clusters, i):
                singleton_merges += 1
                changed = True
                break
        if changed:
            continue

        for i in range(len(clusters)):
            if _split_oversized(clusters, i):
                oversize_splits += 1
                changed = True
                break
        if changed:
            continue

        for i in range(len(clusters)):
            if _normalize_six_day(clusters, i):
                six_day_normalizations += 1
                changed = True
                break

    hist: dict[int, int] = {}
    horizon_count = 0
    for cluster in clusters:
        hist[cluster.length] = hist.get(cluster.length, 0) + 1
        if cluster.horizon_flag:
            horizon_count += 1

    return SwasV2Diagnostics(
        singleton_merges=singleton_merges,
        oversize_splits=oversize_splits,
        six_day_normalizations=six_day_normalizations,
        horizon_clusters=horizon_count,
        week_length_histogram=hist,
    )


def _clusters_to_weeks(clusters: list[_Cluster]) -> tuple[OptimizedWeek, ...]:
    weeks: list[OptimizedWeek] = []
    for week_id, cluster in enumerate(clusters):
        if not cluster.days:
            continue
        weeks.append(
            OptimizedWeek(
                week_id=week_id,
                anchor_id=cluster.anchor_id,
                anchor_boundary_id=cluster.anchor_boundary_id,
                anchor_timestamp_mayan_atomic_s=cluster.anchor_timestamp_mayan_atomic_s,
                si_day_members=tuple(cluster.days),
                anchor_distances=tuple(cluster.distances),
                start_timestamp=cluster.days[0].start_mayan_atomic_s,
                end_timestamp=cluster.days[-1].end_mayan_atomic_s,
                horizon_flag=cluster.horizon_flag,
                cluster_label=cluster.label,
            )
        )
    return tuple(weeks)


def apply_swas_v2_boundary_optimizer(
    v1_model: SwasWeekModel,
    calendar_days: tuple[CalendarDayInstance, ...],
    event_graphs: Mapping[str, tuple[BoundaryEvent, ...]] | None = None,
) -> tuple[SwasWeekModel, SwasV2Diagnostics]:
    """
    Boundary ownership post-pass on SWAS v1 clusters.

    SI-day v1 anchor assignments are preserved; only week membership changes.
    """
    clusters = _v1_to_clusters(v1_model, calendar_days, event_graphs)
    diagnostics = _optimize_clusters(clusters)
    optimized = _clusters_to_weeks(clusters)

    day_to_week_id: dict[tuple[int, int], int] = {}
    day_positions: dict[tuple[int, int], int] = {}
    lunar_weeks: list[LunarWeek] = []

    for week in optimized:
        lunar_weeks.append(
            LunarWeek(
                week_id=week.week_id,
                anchor_id=week.anchor_id,
                anchor_boundary_id=week.anchor_boundary_id,
                anchor_timestamp_mayan_atomic_s=week.anchor_timestamp_mayan_atomic_s,
                si_day_members=week.si_day_members,
                start_timestamp=week.start_timestamp,
                end_timestamp=week.end_timestamp,
            )
        )
        for position, day in enumerate(week.si_day_members, start=1):
            key = _day_key(day)
            day_to_week_id[key] = week.week_id
            day_positions[key] = position

    from CALENDAR.swas_reconciler.lunar_week_assignment import SwasAssignmentDiagnostics

    v2_hist = dict(diagnostics.week_length_histogram)
    model = SwasWeekModel(
        weeks=tuple(lunar_weeks),
        assignments=v1_model.assignments,
        diagnostics=SwasAssignmentDiagnostics(
            week_length_histogram=v2_hist,
            assignment_distances_s=v1_model.diagnostics.assignment_distances_s,
            tie_break_count=v1_model.diagnostics.tie_break_count,
            total_si_days=v1_model.diagnostics.total_si_days,
        ),
        day_to_week_id=day_to_week_id,
        day_positions=day_positions,
    )
    return model, diagnostics
