"""Map static cycles to residual functions over CosmicState(t)."""

from __future__ import annotations

import math
from typing import Callable

from CALENDAR.events.cycles.definitions import CycleKind, StaticBoundary, StaticCycle
from CALENDAR.events.cycles.event_layers import event_layer_for_kind
from CALENDAR.events.cycles.position import (
    aspect_elongation_deg,
    circular_residual_deg,
    ecliptic_separation_deg,
    heliocentric_longitude_rate_deg_per_day,
    scalar_derivative,
)
from CALENDAR.events.cycles.residual_taxonomy import ResidualTaxonomy, residual_taxonomy
from CALENDAR.events.cycles.solar_activity import SOLAR_ACTIVITY_PERIOD_S
from CALENDAR.events.resolver.event_definition import BoundaryEvent
from COSMOLOGY.core.state import CosmicState

StateFn = Callable[[float], CosmicState]

_SCALAR_EPS_S = 60.0
_RATE_KINDS = frozenset({CycleKind.RETROGRADE, CycleKind.PLANETARY_RETROGRADE})


def _sun_longitude(state: CosmicState) -> float:
    return state.sun.ecliptic_longitude_deg


def _lunar_elongation(state: CosmicState) -> float:
    return state.lunar_phase_deg


def _body_longitude(state: CosmicState, body: str) -> float:
    if body == "sun":
        return state.sun.ecliptic_longitude_deg
    if body == "moon":
        return state.moon.ecliptic_longitude_deg
    return state.planets[body].ecliptic_longitude_deg


def solar_activity_index(t: float) -> float:
    """Analytic Schwabe-cycle proxy — long-cycle layer only."""
    return math.sin(2.0 * math.pi * t / SOLAR_ACTIVITY_PERIOD_S)


def scalar_fn_for_cycle(
    state_at: StateFn,
    cycle: StaticCycle,
) -> Callable[[float], float]:
    if cycle.kind == CycleKind.EARTH_ORBITAL_DISTANCE:
        return lambda t: state_at(t).earth.distance_au
    if cycle.kind == CycleKind.LUNAR_DISTANCE:
        return lambda t: state_at(t).moon.distance_au
    if cycle.kind == CycleKind.SOLAR_ACTIVITY:
        return solar_activity_index
    raise ValueError(f"No scalar function for {cycle.kind}")


def planet_longitude_rate(
    state_at: StateFn,
    planet: str,
) -> Callable[[float], float]:
    def _rate(t: float) -> float:
        body = state_at(t).planets[planet]
        vel = body.velocity_au_per_day
        if vel is None:
            raise ValueError(f"Missing velocity for {planet} at t={t}")
        pos = body.position_au
        return heliocentric_longitude_rate_deg_per_day(
            pos.x, pos.y, vel.x, vel.y
        )

    return _rate


def residual_for_boundary(
    state_at: StateFn,
    cycle: StaticCycle,
    boundary: StaticBoundary,
) -> Callable[[float], float]:
    """Return f(t) whose root is the boundary crossing (zero residual)."""
    tax = residual_taxonomy(cycle.kind)

    if tax == ResidualTaxonomy.RATE:
        planet = cycle.body
        if not planet:
            raise ValueError(f"Rate cycle {cycle.cycle_id} missing body")
        return planet_longitude_rate(state_at, planet)

    if tax == ResidualTaxonomy.EXTREMUM:
        scalar_fn = scalar_fn_for_cycle(state_at, cycle)

        def _extremum_residual(t: float) -> float:
            return scalar_derivative(scalar_fn, t, eps_s=_SCALAR_EPS_S)

        return _extremum_residual

    if tax == ResidualTaxonomy.ANGULAR:
        if cycle.kind == CycleKind.PLANETARY_ASPECT:
            body_a, body_b = cycle.body_a, cycle.body_b
            if not body_a or not body_b:
                raise ValueError(f"Aspect cycle {cycle.cycle_id} missing bodies")
            target = boundary.target_angle_deg

            def _aspect_residual(t: float) -> float:
                st = state_at(t)
                elong = aspect_elongation_deg(
                    _body_longitude(st, body_a),
                    _body_longitude(st, body_b),
                )
                return circular_residual_deg(elong, target)

            return _aspect_residual

        angle_fn: Callable[[CosmicState], float]
        if cycle.kind in (CycleKind.SOLAR_ZODIAC, CycleKind.SEASONAL):
            angle_fn = _sun_longitude
        elif cycle.kind == CycleKind.LUNAR_PHASE:
            angle_fn = _lunar_elongation
        else:
            raise ValueError(f"Unsupported angular cycle kind: {cycle.kind}")

        target = boundary.target_angle_deg

        def _angle_residual(t: float) -> float:
            return circular_residual_deg(angle_fn(state_at(t)), target)

        return _angle_residual

    raise ValueError(f"Unsupported residual taxonomy for {cycle.kind}")


def angle_at_boundary(
    state_at: StateFn,
    cycle: StaticCycle,
    boundary: StaticBoundary,
    t: float,
) -> float:
    state = state_at(t)
    if cycle.kind == CycleKind.PLANETARY_ASPECT:
        assert cycle.body_a and cycle.body_b
        return aspect_elongation_deg(
            _body_longitude(state, cycle.body_a),
            _body_longitude(state, cycle.body_b),
        )
    if cycle.kind == CycleKind.LUNAR_PHASE:
        return state.lunar_phase_deg
    if cycle.kind in (CycleKind.SOLAR_ZODIAC, CycleKind.SEASONAL):
        return state.sun.ecliptic_longitude_deg
    raise ValueError(f"Unsupported cycle kind for angle_at_boundary: {cycle.kind}")


def scalar_at_boundary(
    state_at: StateFn,
    cycle: StaticCycle,
    t: float,
) -> float:
    return scalar_fn_for_cycle(state_at, cycle)(t)


def rate_at_boundary(
    state_at: StateFn,
    cycle: StaticCycle,
    t: float,
) -> float:
    planet = cycle.body
    if not planet:
        raise ValueError(f"Rate cycle {cycle.cycle_id} missing body")
    return planet_longitude_rate(state_at, planet)(t)


def make_boundary_event(
    cycle: StaticCycle,
    boundary: StaticBoundary,
    mayan_atomic_s: float,
    residual_error: float,
    *,
    state_at: StateFn | None = None,
) -> BoundaryEvent:
    meta: dict = {
        "label": boundary.label,
        "target_angle_deg": boundary.target_angle_deg,
        "cycle_kind": cycle.kind.value,
        "event_layer": event_layer_for_kind(cycle.kind),
        "residual_taxonomy": residual_taxonomy(cycle.kind).value,
    }
    if cycle.body:
        meta["body"] = cycle.body
    if cycle.body_a:
        meta["body_a"] = cycle.body_a
    if cycle.body_b:
        meta["body_b"] = cycle.body_b
    if state_at is not None:
        st = state_at(mayan_atomic_s)
        if cycle.kind == CycleKind.LUNAR_PHASE:
            meta["elongation_deg"] = st.lunar_phase_deg
        elif cycle.kind in (CycleKind.SOLAR_ZODIAC, CycleKind.SEASONAL):
            meta["sun_longitude_deg"] = st.sun.ecliptic_longitude_deg
        elif cycle.kind == CycleKind.PLANETARY_ASPECT and cycle.body_a and cycle.body_b:
            meta["separation_deg"] = ecliptic_separation_deg(
                _body_longitude(st, cycle.body_a),
                _body_longitude(st, cycle.body_b),
            )
        elif cycle.kind == CycleKind.EARTH_ORBITAL_DISTANCE:
            meta["distance_au"] = st.earth.distance_au
        elif cycle.kind == CycleKind.LUNAR_DISTANCE:
            meta["distance_au"] = st.moon.distance_au
        elif cycle.kind == CycleKind.SOLAR_ACTIVITY:
            meta["activity_index"] = solar_activity_index(mayan_atomic_s)
        elif cycle.kind in _RATE_KINDS and cycle.body:
            meta["longitude_rate_deg_per_day"] = rate_at_boundary(
                state_at, cycle, mayan_atomic_s
            )
    return BoundaryEvent(
        event_type=cycle.kind.value,
        cycle_id=cycle.cycle_id,
        boundary_id=boundary.boundary_id,
        mayan_atomic_s=mayan_atomic_s,
        residual_error=residual_error,
        metadata=meta,
    )
