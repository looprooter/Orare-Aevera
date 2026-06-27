"""Planetary aspect cycles — S¹ separation residuals between body pairs."""

from __future__ import annotations

from CALENDAR.events.cycles.definitions import CycleKind, StaticBoundary, StaticCycle

ASPECT_BOUNDARIES = (
    StaticBoundary(boundary_id="conjunction", label="Conjunction (0°)", target_angle_deg=0.0),
    StaticBoundary(boundary_id="sextile", label="Sextile (60°)", target_angle_deg=60.0),
    StaticBoundary(boundary_id="square", label="Square (90°)", target_angle_deg=90.0),
    StaticBoundary(boundary_id="trine", label="Trine (120°)", target_angle_deg=120.0),
    StaticBoundary(boundary_id="opposition", label="Opposition (180°)", target_angle_deg=180.0),
)

# Pairs using consistent ecliptic longitudes from CosmicState
ASPECT_PAIRS: tuple[tuple[str, str], ...] = (
    ("moon", "sun"),
    ("mars", "jupiter"),
    ("venus", "mars"),
    ("sun", "jupiter"),
)


def aspect_cycle(body_a: str, body_b: str) -> StaticCycle:
    return StaticCycle(
        cycle_id=f"aspect_{body_a}_{body_b}",
        kind=CycleKind.PLANETARY_ASPECT,
        description=f"Ecliptic separation aspects {body_a}–{body_b}",
        boundaries=ASPECT_BOUNDARIES,
        body_a=body_a,
        body_b=body_b,
    )


PLANETARY_ASPECT_CYCLES = tuple(aspect_cycle(a, b) for a, b in ASPECT_PAIRS)
