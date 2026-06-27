"""Phase 10 — Solar System Barycenter foundation tests."""

from __future__ import annotations

import math

import pytest

from COSMOLOGY.astronomy.meeus_ch47_tables import KM_PER_AU
from COSMOLOGY.astronomy.solar_system_barycenter import (
    barycenter_finite,
    compute_ssb_at_time,
    sun_barycentric_state,
)
from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.core.state_vector import BodyReferenceStates
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.reference.planetary_masses import (
    BARYCENTER_BODIES,
    PLANETARY_MASS_RATIO,
    TOTAL_PLANETARY_MASS_RATIO,
)
from COSMOLOGY.stability.report import _TEST_YEARS, _t_atomic_for_year
from COSMOLOGY.utils.frames import ReferenceCenter


@pytest.fixture
def engine() -> CosmicEngine:
    return CosmicEngine(VSOP87Backend())


def test_planetary_mass_registry_complete() -> None:
    assert len(BARYCENTER_BODIES) == 8
    assert abs(sum(PLANETARY_MASS_RATIO.values()) - TOTAL_PLANETARY_MASS_RATIO) < 1e-20
    assert PLANETARY_MASS_RATIO["jupiter"] > PLANETARY_MASS_RATIO["saturn"]


def test_ssb_j2000_sun_offset_magnitude(engine: CosmicEngine) -> None:
    t = _t_atomic_for_year(2000)
    ssb = engine.compute_ssb(t)
    sun = engine.sun_barycentric_state(t)
    assert barycenter_finite(ssb)
    assert ssb.planetary_mass_contributions_pct["jupiter"] > ssb.planetary_mass_contributions_pct["saturn"]
    # Horizons J2000 |r_sun| w.r.t. SSB ≈ 0.00765 AU (~1.15×10⁶ km)
    assert 0.005 < sun.distance_from_ssb_au < 0.012
    assert 800_000 < sun.distance_from_ssb_km < 1_500_000
    assert ssb.distance_from_sun_au == pytest.approx(sun.distance_from_ssb_au, rel=1e-9)


def test_body_reference_states_dual_center(engine: CosmicEngine) -> None:
    t = _t_atomic_for_year(2000)
    refs = engine.compute_body_reference_states("mars", t)
    assert isinstance(refs, BodyReferenceStates)
    assert refs.heliocentric.origin == ReferenceCenter.HELIOCENTRIC
    assert refs.barycentric.origin == ReferenceCenter.BARYCENTRIC
    assert refs.heliocentric.position_au.magnitude() > 0
    assert refs.barycentric.position_au.magnitude() > 0


def test_heliocentric_api_unchanged(engine: CosmicEngine) -> None:
    t = _t_atomic_for_year(2000)
    state = engine.compute_state(t)
    assert state.sun.center.value == "geocentric"
    earth = engine.compute_planet_state("earth", t)
    assert earth.heliocentric is True
    assert math.isfinite(state.sun.ecliptic_longitude_deg)


@pytest.mark.parametrize("year", _TEST_YEARS)
def test_barycenter_finite_at_year(engine: CosmicEngine, year: int) -> None:
    t = _t_atomic_for_year(year)
    ssb = compute_ssb_at_time(engine, t)
    assert barycenter_finite(ssb)
    sun = sun_barycentric_state(ssb)
    assert math.isfinite(sun.distance_from_ssb_km)
    assert sun.distance_from_ssb_km < 0.02 * KM_PER_AU  # SSB always within ~0.02 AU of Sun
    assert ssb.total_mass_ratio > 1.0  # includes M☉
