"""Layer grouping builders for Phase 7 event richness."""

from __future__ import annotations

from CALENDAR.events.cycles.definitions import CycleKind
from CALENDAR.events.cycles.event_layers import event_layer_for_kind
from CALENDAR.events.cycles.registry import get_static_cycle
from CALENDAR.indexer.dynamic.instances import (
    OrbitalExtremeInstance,
    PlanetaryAspectInstance,
    RetrogradeWindowInstance,
)
from CALENDAR.events.resolver.event_definition import BoundaryEvent


def build_event_layers(
    event_graphs: dict[str, tuple[BoundaryEvent, ...]],
) -> dict[str, str]:
    layers: dict[str, str] = {}
    for cycle_id in event_graphs:
        try:
            cycle = get_static_cycle(cycle_id)
        except KeyError:
            continue
        layers[cycle_id] = event_layer_for_kind(cycle.kind)
    return layers


def build_planetary_aspects(
    event_graphs: dict[str, tuple[BoundaryEvent, ...]],
) -> tuple[PlanetaryAspectInstance, ...]:
    aspects: list[PlanetaryAspectInstance] = []
    for cycle_id, events in event_graphs.items():
        try:
            cycle = get_static_cycle(cycle_id)
        except KeyError:
            continue
        if cycle.kind != CycleKind.PLANETARY_ASPECT or not cycle.body_a or not cycle.body_b:
            continue
        ordered = tuple(sorted(events, key=lambda e: e.mayan_atomic_s))
        for i, ev in enumerate(ordered):
            t_peak = ev.mayan_atomic_s
            if i > 0:
                start = (ordered[i - 1].mayan_atomic_s + t_peak) * 0.5
            else:
                start = t_peak
            if i + 1 < len(ordered):
                end = (t_peak + ordered[i + 1].mayan_atomic_s) * 0.5
            else:
                end = t_peak
            aspects.append(
                PlanetaryAspectInstance(
                    body_a=cycle.body_a,
                    body_b=cycle.body_b,
                    aspect_type=ev.boundary_id,
                    start_mayan_atomic_s=start,
                    end_mayan_atomic_s=end,
                    peak_mayan_atomic_s=t_peak,
                    cycle_id=cycle_id,
                    peak_event=ev,
                )
            )
    return tuple(aspects)


def build_orbital_extremes(
    event_graphs: dict[str, tuple[BoundaryEvent, ...]],
) -> tuple[OrbitalExtremeInstance, ...]:
    extremes: list[OrbitalExtremeInstance] = []
    for cycle_id in ("earth_orbital_distance", "lunar_distance"):
        for ev in event_graphs.get(cycle_id, ()):
            body = str(ev.metadata.get("body", "earth" if "earth" in cycle_id else "moon"))
            extremes.append(
                OrbitalExtremeInstance(
                    body=body,
                    extreme_type=ev.boundary_id,
                    t=ev.mayan_atomic_s,
                    event=ev,
                )
            )
    return tuple(extremes)


def build_retrograde_windows(
    event_graphs: dict[str, tuple[BoundaryEvent, ...]],
) -> tuple[RetrogradeWindowInstance, ...]:
    windows: list[RetrogradeWindowInstance] = []
    for cycle_id, events in event_graphs.items():
        if not cycle_id.startswith("retrograde_"):
            continue
        planet = cycle_id.removeprefix("retrograde_")
        starts = tuple(
            sorted(
                (e for e in events if e.boundary_id == "retrograde_start"),
                key=lambda e: e.mayan_atomic_s,
            )
        )
        ends = tuple(
            sorted(
                (e for e in events if e.boundary_id == "retrograde_end"),
                key=lambda e: e.mayan_atomic_s,
            )
        )
        end_idx = 0
        for start_ev in starts:
            t_start = start_ev.mayan_atomic_s
            while end_idx < len(ends) and ends[end_idx].mayan_atomic_s <= t_start:
                end_idx += 1
            if end_idx >= len(ends):
                break
            end_ev = ends[end_idx]
            windows.append(
                RetrogradeWindowInstance(
                    body=planet,
                    start=t_start,
                    end=end_ev.mayan_atomic_s,
                    start_event=start_ev,
                    end_event=end_ev,
                )
            )
            end_idx += 1
    return tuple(windows)
