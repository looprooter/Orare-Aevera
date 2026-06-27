"""Validate populated EVENT_GRAPHS — read-only checks."""

from __future__ import annotations

import json
from pathlib import Path

from CALENDAR.events.cycles.lunar_phase import LUNAR_PHASE_BOUNDARIES
from CALENDAR.events.cycles.registry import get_static_cycle
from CALENDAR.events.cycles.seasonal import SEASONAL_BOUNDARIES
from CALENDAR.events.cycles.solar_zodiac import SIGN_NAMES
from CALENDAR.events.graphs.horizon import MIN_LUNAR_SYNODIC_S, RESIDUAL_TOLERANCE_DEG
from CALENDAR.events.graphs.storage import (
    graphs_root,
    read_event_graph,
    read_graph_metadata,
    validate_graph_payload,
)
from CALENDAR.events.resolver.event_definition import BoundaryEvent


class GraphValidationError(Exception):
    pass


def _boundary_ids(cycle_id: str) -> frozenset[str]:
    return frozenset(b.boundary_id for b in get_static_cycle(cycle_id).boundaries)


def validate_event_ordering(events: tuple[BoundaryEvent, ...]) -> None:
    for i in range(len(events) - 1):
        if events[i + 1].mayan_atomic_s <= events[i].mayan_atomic_s:
            raise GraphValidationError(
                f"Non-monotonic timestamp at index {i}: "
                f"{events[i].mayan_atomic_s} >= {events[i + 1].mayan_atomic_s}"
            )


def validate_residuals(
    events: tuple[BoundaryEvent, ...],
    *,
    tol_deg: float = RESIDUAL_TOLERANCE_DEG,
) -> None:
    for i, ev in enumerate(events):
        if abs(ev.residual_error) > tol_deg:
            raise GraphValidationError(
                f"Event {i} ({ev.boundary_id}) residual {ev.residual_error} > {tol_deg}"
            )


def validate_horizon_membership(
    events: tuple[BoundaryEvent, ...],
    *,
    t_start: float,
    t_end: float,
) -> None:
    for i, ev in enumerate(events):
        if ev.mayan_atomic_s < t_start or ev.mayan_atomic_s > t_end:
            raise GraphValidationError(
                f"Event {i} t={ev.mayan_atomic_s} outside horizon [{t_start}, {t_end}]"
            )


def validate_boundary_membership(events: tuple[BoundaryEvent, ...], cycle_id: str) -> None:
    allowed = _boundary_ids(cycle_id)
    for i, ev in enumerate(events):
        if ev.cycle_id != cycle_id:
            raise GraphValidationError(f"Event {i} cycle_id {ev.cycle_id} != {cycle_id}")
        if ev.boundary_id not in allowed:
            raise GraphValidationError(f"Event {i} unknown boundary_id {ev.boundary_id}")


def _validate_cyclic_sequence(
    events: tuple[BoundaryEvent, ...],
    expected_order: tuple[str, ...],
    *,
    label: str,
) -> None:
    if not events:
        return
    order = tuple(expected_order)
    n = len(order)
    try:
        start = order.index(events[0].boundary_id)
    except ValueError as exc:
        raise GraphValidationError(
            f"{label}: first event boundary {events[0].boundary_id} not in cycle"
        ) from exc
    for i, ev in enumerate(events):
        expected = order[(start + i) % n]
        if ev.boundary_id != expected:
            raise GraphValidationError(
                f"{label} sequence break at index {i}: "
                f"expected {expected}, got {ev.boundary_id}"
            )


def validate_solar_zodiac(events: tuple[BoundaryEvent, ...]) -> None:
    expected = tuple(f"{name}_ingress" for name in SIGN_NAMES)
    _validate_cyclic_sequence(events, expected, label="Solar zodiac")


def validate_seasonal(events: tuple[BoundaryEvent, ...]) -> None:
    expected = tuple(b.boundary_id for b in SEASONAL_BOUNDARIES)
    _validate_cyclic_sequence(events, expected, label="Seasonal")


def validate_lunar_phase(events: tuple[BoundaryEvent, ...]) -> None:
    expected = tuple(b.boundary_id for b in LUNAR_PHASE_BOUNDARIES)
    _validate_cyclic_sequence(events, expected, label="Lunar phase")
    nm_times = [e.mayan_atomic_s for e in events if e.boundary_id == "new_moon"]
    for t0, t1 in zip(nm_times, nm_times[1:]):
        if t1 - t0 < MIN_LUNAR_SYNODIC_S:
            raise GraphValidationError(
                f"New moon interval {t1 - t0}s below sanity bound {MIN_LUNAR_SYNODIC_S}s"
            )


def validate_cycle_graph(cycle_id: str, *, base: Path | None = None) -> dict:
    meta = read_graph_metadata(cycle_id, base=base)
    validate_graph_payload(meta)
    events = read_event_graph(cycle_id, base=base, validate=True)

    if meta["event_count"] != len(events):
        raise GraphValidationError("event_count mismatch after load")

    horizon = meta["horizon"]
    t_start = float(horizon["t_start_mayan_atomic_s"])
    t_end = float(horizon["t_end_mayan_atomic_s"])

    validate_event_ordering(events)
    validate_residuals(events)
    validate_horizon_membership(events, t_start=t_start, t_end=t_end)
    validate_boundary_membership(events, cycle_id)

    if cycle_id == "solar_zodiac":
        validate_solar_zodiac(events)
    elif cycle_id == "seasonal":
        validate_seasonal(events)
    elif cycle_id == "lunar_phase":
        validate_lunar_phase(events)

    return meta


def validate_registry(
    *,
    base: Path | None = None,
    expected_cycles: tuple[str, ...] = ("solar_zodiac", "seasonal", "lunar_phase"),
) -> None:
    root = graphs_root(base)
    reg_path = root / "registry.json"
    if not reg_path.exists():
        raise GraphValidationError("registry.json missing")

    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    if reg.get("cosmology_version") != "cosmology_v1":
        raise GraphValidationError("registry cosmology_version must be cosmology_v1")

    cycles = reg.get("cycles", {})
    for cid in expected_cycles:
        if cid not in cycles:
            raise GraphValidationError(f"registry missing cycle {cid}")
        graph_path = root / cycles[cid]
        if not graph_path.is_file():
            raise GraphValidationError(f"registry references missing file {graph_path}")
