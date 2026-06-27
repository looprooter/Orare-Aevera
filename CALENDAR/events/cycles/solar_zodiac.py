"""Solar zodiac — 12 equal 30° ecliptic longitude partitions (boundary definitions only)."""

from __future__ import annotations

from CALENDAR.events.cycles.definitions import CycleKind, StaticBoundary, StaticCycle

SIGN_NAMES = (
    "aries",
    "taurus",
    "gemini",
    "cancer",
    "leo",
    "virgo",
    "libra",
    "scorpio",
    "sagittarius",
    "capricorn",
    "aquarius",
    "pisces",
)

_BOUNDARIES = tuple(
    StaticBoundary(
        boundary_id=f"{name}_ingress",
        label=f"{name.title()} ingress",
        target_angle_deg=float(i * 30),
    )
    for i, name in enumerate(SIGN_NAMES)
)

SOLAR_ZODIAC_CYCLE = StaticCycle(
    cycle_id="solar_zodiac",
    kind=CycleKind.SOLAR_ZODIAC,
    description="Geocentric solar ecliptic longitude — 12 × 30° sign ingress boundaries",
    boundaries=_BOUNDARIES,
    body="sun",
)
