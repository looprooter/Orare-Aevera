"""Planetary retrograde — heliocentric longitude rate crossings (Type B)."""

from __future__ import annotations

from CALENDAR.events.cycles.definitions import CycleKind, StaticBoundary, StaticCycle

RETROGRADE_BOUNDARIES = (
    StaticBoundary(
        boundary_id="station_direct",
        label="Station (longitude rate = 0)",
        target_angle_deg=0.0,
    ),
    StaticBoundary(
        boundary_id="retrograde_start",
        label="Retrograde start (rate + → −)",
        target_angle_deg=0.0,
    ),
    StaticBoundary(
        boundary_id="retrograde_end",
        label="Retrograde end (rate − → +)",
        target_angle_deg=0.0,
    ),
)

RETROGRADE_PLANETS = ("mercury", "venus", "mars", "jupiter", "saturn", "uranus", "neptune")


def retrograde_cycle(planet: str) -> StaticCycle:
    return StaticCycle(
        cycle_id=f"retrograde_{planet}",
        kind=CycleKind.PLANETARY_RETROGRADE,
        description=f"Heliocentric {planet} ecliptic longitude rate events",
        boundaries=RETROGRADE_BOUNDARIES,
        body=planet,
    )


RETROGRADE_CYCLES = tuple(retrograde_cycle(p) for p in RETROGRADE_PLANETS)

# Legacy single-boundary alias for tests referencing station-only cycles
RETROGRADE_STATION_BOUNDARY = RETROGRADE_BOUNDARIES[0]
