"""Earth–Sun orbital distance extremes (perihelion / aphelion)."""

from __future__ import annotations

from CALENDAR.events.cycles.definitions import CycleKind, StaticBoundary, StaticCycle

EARTH_ORBITAL_BOUNDARIES = (
    StaticBoundary(
        boundary_id="perihelion",
        label="Perihelion (minimum Earth–Sun distance)",
        target_angle_deg=0.0,
    ),
    StaticBoundary(
        boundary_id="aphelion",
        label="Aphelion (maximum Earth–Sun distance)",
        target_angle_deg=0.0,
    ),
)

EARTH_ORBITAL_DISTANCE_CYCLE = StaticCycle(
    cycle_id="earth_orbital_distance",
    kind=CycleKind.EARTH_ORBITAL_DISTANCE,
    description="Earth heliocentric distance extrema (Type C scalar)",
    boundaries=EARTH_ORBITAL_BOUNDARIES,
    body="earth",
)
