"""Lunar phase cycle — Sun–Moon elongation event triggers."""

from __future__ import annotations

from CALENDAR.events.cycles.definitions import CycleKind, StaticBoundary, StaticCycle

LUNAR_PHASE_BOUNDARIES = (
    StaticBoundary("new_moon", "New Moon", 0.0),
    StaticBoundary("first_quarter", "First Quarter", 90.0),
    StaticBoundary("full_moon", "Full Moon", 180.0),
    StaticBoundary("last_quarter", "Last Quarter", 270.0),
)

LUNAR_PHASE_CYCLE = StaticCycle(
    cycle_id="lunar_phase",
    kind=CycleKind.LUNAR_PHASE,
    description="Geocentric Sun–Moon elongation (phase angle) quarter and syzygy boundaries",
    boundaries=LUNAR_PHASE_BOUNDARIES,
    body="moon",
)
