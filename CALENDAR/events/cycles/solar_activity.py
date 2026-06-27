"""Solar activity long-cycle layer — analytic proxy curve (Type C extremum)."""

from __future__ import annotations

from CALENDAR.events.cycles.definitions import CycleKind, StaticBoundary, StaticCycle

# ~11-year Schwabe cycle proxy (seconds); not COSMOLOGY-dependent
SOLAR_ACTIVITY_PERIOD_S = 11.0 * 365.25 * 86400.0

SOLAR_ACTIVITY_BOUNDARIES = (
    StaticBoundary(
        boundary_id="solar_maximum",
        label="Solar maximum (activity peak)",
        target_angle_deg=0.0,
    ),
    StaticBoundary(
        boundary_id="solar_minimum",
        label="Solar minimum (activity trough)",
        target_angle_deg=0.0,
    ),
)

SOLAR_ACTIVITY_CYCLE = StaticCycle(
    cycle_id="solar_activity",
    kind=CycleKind.SOLAR_ACTIVITY,
    description="Solar activity extrema on analytic long-cycle proxy",
    boundaries=SOLAR_ACTIVITY_BOUNDARIES,
    body="sun",
)
