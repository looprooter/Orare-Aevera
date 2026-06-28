"""Generate EVENT_GRAPHS by sequential EVENT_RESOLVER solves."""

from __future__ import annotations

from CALENDAR.events.cycles.registry import get_static_cycle
from CALENDAR.events.graphs.horizon import (
    ADVANCE_AFTER_EVENT_S,
    HORIZON_END_MAYAN_ATOMIC_S,
    HORIZON_START_MAYAN_ATOMIC_S,
    PRIMARY_GRAPH_CYCLES,
)
from CALENDAR.events.graphs.storage import (
    DEFAULT_CALENDAR_MODEL_ID,
    DEFAULT_COSMOLOGY_VERSION,
    graphs_package_root,
    write_event_graph,
    write_registry,
)
from CALENDAR.events.resolver.event_definition import BoundaryEvent
from CALENDAR.events.resolver.resolver import EventResolver, default_state_fn
from CALENDAR.events.resolver.solver import BracketError


def resolve_next_in_horizon(
    resolver: EventResolver,
    cycle_id: str,
    t_after: float,
    *,
    t_horizon_end: float,
) -> BoundaryEvent | None:
    """
    Chronologically next boundary crossing for cycle_id after t_after.

    Used once to locate the first event; thereafter cyclic order applies.
    """
    cycle = get_static_cycle(cycle_id)
    best: BoundaryEvent | None = None
    for boundary in cycle.boundaries:
        try:
            candidate = resolver.solve_next_event(
                cycle_id,
                boundary.boundary_id,
                t_after,
            )
        except BracketError:
            continue
        if candidate.mayan_atomic_s > t_horizon_end:
            continue
        if best is None or candidate.mayan_atomic_s < best.mayan_atomic_s:
            best = candidate
    return best


def generate_cycle_events(
    cycle_id: str,
    *,
    t_start: float = HORIZON_START_MAYAN_ATOMIC_S,
    t_end: float = HORIZON_END_MAYAN_ATOMIC_S,
    resolver: EventResolver | None = None,
) -> tuple[BoundaryEvent, ...]:
    """
    Resolve all boundary events for one cycle within [t_start, t_end].

    Each event uses solve_next_event with t_after = prior.t + 1.0 s only.
    After the first event, boundaries follow static CYCLES declaration order
    cyclically (monotonic forward physics for primary calendar cycles).
    """
    res = resolver or EventResolver(default_state_fn())
    cycle = get_static_cycle(cycle_id)
    boundary_ids = tuple(b.boundary_id for b in cycle.boundaries)
    n = len(boundary_ids)

    first = resolve_next_in_horizon(res, cycle_id, t_start, t_horizon_end=t_end)
    if first is None:
        return ()

    events: list[BoundaryEvent] = [first]
    t_cursor = first.mayan_atomic_s + ADVANCE_AFTER_EVENT_S
    start_idx = boundary_ids.index(first.boundary_id)

    while t_cursor < t_end:
        idx = (start_idx + len(events)) % n
        boundary_id = boundary_ids[idx]
        try:
            ev = res.solve_next_event(cycle_id, boundary_id, t_cursor)
        except BracketError:
            break
        if ev.mayan_atomic_s > t_end:
            break
        events.append(ev)
        t_cursor = ev.mayan_atomic_s + ADVANCE_AFTER_EVENT_S

    return tuple(events)


def generation_horizon_metadata(
    *,
    t_start: float = HORIZON_START_MAYAN_ATOMIC_S,
    t_end: float = HORIZON_END_MAYAN_ATOMIC_S,
) -> dict[str, float]:
    return {
        "t_start_mayan_atomic_s": t_start,
        "t_end_mayan_atomic_s": t_end,
    }


def generate_primary_graphs(
    *,
    t_start: float = HORIZON_START_MAYAN_ATOMIC_S,
    t_end: float = HORIZON_END_MAYAN_ATOMIC_S,
    base=None,
) -> dict[str, tuple[BoundaryEvent, ...]]:
    """Generate and persist mandatory primary cycle graphs."""
    root = base if base is not None else graphs_package_root()
    resolver = EventResolver(default_state_fn())
    horizon = generation_horizon_metadata(t_start=t_start, t_end=t_end)
    results: dict[str, tuple[BoundaryEvent, ...]] = {}

    for cycle_id in PRIMARY_GRAPH_CYCLES:
        print(f"Generating {cycle_id}...", flush=True)
        events = generate_cycle_events(
            cycle_id,
            t_start=t_start,
            t_end=t_end,
            resolver=resolver,
        )
        write_event_graph(
            cycle_id,
            events,
            base=root,
            cosmology_version=DEFAULT_COSMOLOGY_VERSION,
            calendar_model_id=DEFAULT_CALENDAR_MODEL_ID,
            horizon=horizon,
        )
        results[cycle_id] = events
        print(f"  {cycle_id}: {len(events)} events", flush=True)

    write_registry(
        PRIMARY_GRAPH_CYCLES,
        base=root,
        cosmology_version=DEFAULT_COSMOLOGY_VERSION,
        calendar_model_id=DEFAULT_CALENDAR_MODEL_ID,
    )
    return results
