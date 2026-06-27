"""Phase 7 — planetary L/B/R, Cartesian position, finite-difference velocity."""

from __future__ import annotations

import math

from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.observatory.snapshots import BLUE_MOON_2026
from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch


def test_mars_distance_physical_at_blue_moon() -> None:
    engine = CosmicEngine(VSOP87Backend())
    t = mayan_seconds_since_epoch(BLUE_MOON_2026.utc)
    mars = engine.compute_planet_state("mars", t)
    assert 1.3 < mars.distance_au < 1.7
    assert mars.position_au is not None
    assert abs(mars.position_au.x) + abs(mars.position_au.y) > 0


def test_planet_has_velocity() -> None:
    engine = CosmicEngine(VSOP87Backend())
    t = mayan_seconds_since_epoch(BLUE_MOON_2026.utc)
    jup = engine.compute_planet_state("jupiter", t)
    assert jup.velocity_au_per_day is not None
    v = jup.velocity_au_per_day
    speed = math.sqrt(v.x * v.x + v.y * v.y + v.z * v.z)
    assert 0.001 < speed < 0.05


def test_earth_heliocentric_near_one_au() -> None:
    engine = CosmicEngine(VSOP87Backend())
    t = mayan_seconds_since_epoch(BLUE_MOON_2026.utc)
    earth = engine.compute_planet_state("earth", t)
    assert 0.98 < earth.distance_au < 1.02
