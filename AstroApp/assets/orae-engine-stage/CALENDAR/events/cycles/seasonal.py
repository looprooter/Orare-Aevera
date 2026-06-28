"""Seasonal cycle — solar ecliptic longitude equinox and solstice boundaries."""

from __future__ import annotations

from CALENDAR.events.cycles.definitions import CycleKind, StaticBoundary, StaticCycle

SEASONAL_BOUNDARIES = (
    StaticBoundary("vernal_equinox", "Vernal Equinox", 0.0),
    StaticBoundary("summer_solstice", "Summer Solstice", 90.0),
    StaticBoundary("autumn_equinox", "Autumn Equinox", 180.0),
    StaticBoundary("winter_solstice", "Winter Solstice", 270.0),
)

SEASONAL_CYCLE = StaticCycle(
    cycle_id="seasonal",
    kind=CycleKind.SEASONAL,
    description="Geocentric solar ecliptic longitude seasonal quarter points",
    boundaries=SEASONAL_BOUNDARIES,
    body="sun",
)
