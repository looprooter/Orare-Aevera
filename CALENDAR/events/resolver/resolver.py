"""EVENT_RESOLVER — sole path from static cycles to boundary timestamps."""

from __future__ import annotations

from typing import Callable

from CALENDAR.events.cycles.definitions import CycleKind
from CALENDAR.events.cycles.position import (
    is_boundary_match,
    is_extremum_boundary_match,
    is_rate_boundary_match,
)
from CALENDAR.events.cycles.registry import get_static_cycle
from CALENDAR.events.cycles.residual_taxonomy import ResidualTaxonomy, residual_taxonomy
from CALENDAR.events.resolver.boundary_conditions import (
    angle_at_boundary,
    make_boundary_event,
    rate_at_boundary,
    residual_for_boundary,
    scalar_at_boundary,
)
from CALENDAR.events.resolver.event_definition import BoundaryEvent
from CALENDAR.events.resolver.solver import BracketError, solve_root
from COSMOLOGY.core.state import CosmicState

StateFn = Callable[[float], CosmicState]

_ROOT_ADVANCE_S = 1.0
_MAX_ROOT_SEARCH = 16
_VALIDATION_EPS_S = 3600.0


class EventResolver:
    """
    Solve f(state(t)) = 0 for a single static cycle boundary after t_after.

    Uses COSMOLOGY only via state_at(t). No grouping, indexing, or sequences.
    """

    def __init__(self, state_at: StateFn | None = None) -> None:
        if state_at is None:
            state_at = default_state_fn()
        self._state_at = state_at

    def solve_next_event(
        self,
        cycle_id: str,
        boundary_id: str,
        t_after: float,
        *,
        direction: float = 1.0,
        initial_step_s: float = 86400.0,
    ) -> BoundaryEvent:
        cycle = get_static_cycle(cycle_id)
        boundary = _find_boundary(cycle, boundary_id)
        residual = residual_for_boundary(self._state_at, cycle, boundary)
        tax = residual_taxonomy(cycle.kind)
        t_cursor = t_after
        result = None
        for _ in range(_MAX_ROOT_SEARCH):
            result = solve_root(
                residual,
                t_cursor,
                direction=direction,
                initial_step_s=initial_step_s,
            )
            t0 = result.mayan_atomic_s
            if tax == ResidualTaxonomy.ANGULAR:
                angle = angle_at_boundary(
                    self._state_at, cycle, boundary, t0
                )
                if is_boundary_match(angle, boundary.target_angle_deg):
                    break
            elif tax == ResidualTaxonomy.RATE:
                rb = rate_at_boundary(
                    self._state_at, cycle, t0 - _VALIDATION_EPS_S * direction
                )
                ra = rate_at_boundary(
                    self._state_at, cycle, t0 + _VALIDATION_EPS_S * direction
                )
                if is_rate_boundary_match(boundary.boundary_id, rb, ra):
                    break
            elif tax == ResidualTaxonomy.EXTREMUM:
                vb = scalar_at_boundary(
                    self._state_at, cycle, t0 - _VALIDATION_EPS_S * direction
                )
                va = scalar_at_boundary(self._state_at, cycle, t0)
                vf = scalar_at_boundary(
                    self._state_at, cycle, t0 + _VALIDATION_EPS_S * direction
                )
                if is_extremum_boundary_match(boundary.boundary_id, vb, va, vf):
                    break
            else:
                break
            t_cursor = t0 + _ROOT_ADVANCE_S * direction
        else:
            raise BracketError(
                f"No validated root for {cycle_id}/{boundary_id} after t={t_after}"
            )
        assert result is not None
        return make_boundary_event(
            cycle,
            boundary,
            result.mayan_atomic_s,
            result.residual,
            state_at=self._state_at,
        )


def _find_boundary(cycle, boundary_id: str):
    for b in cycle.boundaries:
        if b.boundary_id == boundary_id:
            return b
    raise KeyError(f"Boundary {boundary_id} not in cycle {cycle.cycle_id}")


def default_state_fn() -> StateFn:
    from COSMOLOGY import compute_state

    return compute_state
