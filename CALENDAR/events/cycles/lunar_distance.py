"""Earth–Moon distance extremes (perigee / apogee)."""

from __future__ import annotations

from CALENDAR.events.cycles.definitions import CycleKind, StaticBoundary, StaticCycle

LUNAR_DISTANCE_BOUNDARIES = (
    StaticBoundary(
        boundary_id="perigee",
        label="Lunar perigee (minimum geocentric distance)",
        target_angle_deg=0.0,
    ),
    StaticBoundary(
        boundary_id="apogee",
        label="Lunar apogee (maximum geocentric distance)",
        target_angle_deg=0.0,
    ),
)

LUNAR_DISTANCE_CYCLE = StaticCycle(
    cycle_id="lunar_distance",
    kind=CycleKind.LUNAR_DISTANCE,
    description="Moon geocentric distance extrema (Type C scalar)",
    boundaries=LUNAR_DISTANCE_BOUNDARIES,
    body="moon",
)
