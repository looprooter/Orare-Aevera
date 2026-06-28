"""Graph and registry audit metrics — read-only."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from CALENDAR.indexer.dynamic.instances import DynamicCycleRegistry
from CALENDAR.events.graphs.storage import read_event_graph, read_graph_metadata
from CALENDAR.events.resolver.event_definition import BoundaryEvent


@dataclass(frozen=True)
class GraphAuditRecord:
    cycle_id: str
    event_count: int
    horizon_start: float
    horizon_end: float
    avg_residual_error: float
    max_residual_error: float
    min_residual_error: float
    worst_event_boundary_id: str
    worst_event_mayan_atomic_s: float


@dataclass(frozen=True)
class RegistryAuditRecord:
    lunar_month_count: int
    lunar_shortest_s: float | None
    lunar_longest_s: float | None
    lunar_avg_s: float | None
    solar_year_count: int
    solar_shortest_s: float | None
    solar_longest_s: float | None
    solar_avg_s: float | None
    zodiac_window_count: int
    zodiac_shortest_s: float | None
    zodiac_longest_s: float | None
    zodiac_avg_s: float | None


def audit_graph(cycle_id: str, *, base=None) -> GraphAuditRecord:
    meta = read_graph_metadata(cycle_id, base=base)
    events = read_event_graph(cycle_id, base=base, validate=True)
    residuals = [abs(e.residual_error) for e in events]
    worst = max(events, key=lambda e: abs(e.residual_error))
    h = meta["horizon"]
    return GraphAuditRecord(
        cycle_id=cycle_id,
        event_count=meta["event_count"],
        horizon_start=float(h["t_start_mayan_atomic_s"]),
        horizon_end=float(h["t_end_mayan_atomic_s"]),
        avg_residual_error=sum(residuals) / len(residuals) if residuals else 0.0,
        max_residual_error=max(residuals) if residuals else 0.0,
        min_residual_error=min(residuals) if residuals else 0.0,
        worst_event_boundary_id=worst.boundary_id,
        worst_event_mayan_atomic_s=worst.mayan_atomic_s,
    )


def audit_registry(registry: DynamicCycleRegistry) -> RegistryAuditRecord:
    def _stats(durations: list[float]):
        if not durations:
            return None, None, None
        return min(durations), max(durations), sum(durations) / len(durations)

    lunar_d = [m.duration_mayan_atomic_s for m in registry.lunar_months]
    solar_d = [y.duration_mayan_atomic_s for y in registry.solar_years]
    zodiac_d = [w.duration_mayan_atomic_s for w in registry.zodiac_windows]

    ls, ll, la = _stats(lunar_d)
    ss, sl, sa = _stats(solar_d)
    zs, zl, za = _stats(zodiac_d)

    return RegistryAuditRecord(
        lunar_month_count=len(registry.lunar_months),
        lunar_shortest_s=ls,
        lunar_longest_s=ll,
        lunar_avg_s=la,
        solar_year_count=len(registry.solar_years),
        solar_shortest_s=ss,
        solar_longest_s=sl,
        solar_avg_s=sa,
        zodiac_window_count=len(registry.zodiac_windows),
        zodiac_shortest_s=zs,
        zodiac_longest_s=zl,
        zodiac_avg_s=za,
    )


def graph_events_unchanged(
    before: dict[str, tuple[BoundaryEvent, ...]],
    after: dict[str, tuple[BoundaryEvent, ...]],
) -> bool:
    for cycle_id in before:
        b = before[cycle_id]
        a = after[cycle_id]
        if len(b) != len(a):
            return False
        for e0, e1 in zip(b, a):
            if e0.mayan_atomic_s != e1.mayan_atomic_s:
                return False
            if e0.boundary_id != e1.boundary_id:
                return False
            if e0.residual_error != e1.residual_error:
                return False
    return True


def registry_audit_dict(record: RegistryAuditRecord) -> dict[str, Any]:
    return {
        "lunar": {
            "count": record.lunar_month_count,
            "shortest_s": record.lunar_shortest_s,
            "longest_s": record.lunar_longest_s,
            "average_s": record.lunar_avg_s,
        },
        "solar_years": {
            "count": record.solar_year_count,
            "shortest_s": record.solar_shortest_s,
            "longest_s": record.solar_longest_s,
            "average_s": record.solar_avg_s,
        },
        "zodiac_windows": {
            "count": record.zodiac_window_count,
            "shortest_s": record.zodiac_shortest_s,
            "longest_s": record.zodiac_longest_s,
            "average_s": record.zodiac_avg_s,
        },
    }
