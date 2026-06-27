"""Phase 7.1 — strict planetary pipeline unification tests."""

from __future__ import annotations

import inspect
from unittest.mock import patch

import pytest

from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris.kepler import KeplerFallbackBackend
from COSMOLOGY.ephemeris.planet_pipeline import (
    CANONICAL_PLANET_BODIES,
    SOURCE_TAG,
    compute_vsop87b_planet_state,
    evaluate_vsop87b_lbr,
)
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.observatory.snapshots import BLUE_MOON_2026
from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch
from COSMOLOGY.utils.constants import PLANETS


@pytest.fixture
def engine() -> CosmicEngine:
    return CosmicEngine(VSOP87Backend())


def test_all_canonical_bodies_use_same_lbr_entrypoint(engine: CosmicEngine) -> None:
    t = mayan_seconds_since_epoch(BLUE_MOON_2026.utc)
    calls: list[str] = []
    original = evaluate_vsop87b_lbr

    def spy(body: str, tt: float):
        calls.append(body.lower())
        return original(body, tt)

    with patch(
        "COSMOLOGY.ephemeris.planet_pipeline.evaluate_vsop87b_lbr",
        side_effect=spy,
    ):
        for body in CANONICAL_PLANET_BODIES:
            engine.compute_planet_state(body, t)

    assert set(calls) == set(CANONICAL_PLANET_BODIES)
    for body in CANONICAL_PLANET_BODIES:
        assert calls.count(body) >= 3, f"{body} must use LBR for position and FD velocity"


def test_no_r_equals_one_au_placeholder_for_mars(engine: CosmicEngine) -> None:
    t = mayan_seconds_since_epoch(BLUE_MOON_2026.utc)
    mars = engine.compute_planet_state("mars", t)
    assert mars.source == SOURCE_TAG
    assert mars.heliocentric is True
    assert abs(mars.distance_au - 1.0) > 0.1
    assert 1.3 < mars.distance_au < 1.7


def test_b_latitude_from_vsop87b_not_hardcoded_zero(engine: CosmicEngine) -> None:
    t = mayan_seconds_since_epoch(BLUE_MOON_2026.utc)
    lon, lat, dist = evaluate_vsop87b_lbr("mercury", t)
    assert dist > 0.2
    assert abs(lat) > 0.01 or abs(engine.compute_planet_state("mercury", t).ecliptic_latitude_deg) > 0.1


def test_planet_state_has_velocity_and_position(engine: CosmicEngine) -> None:
    t = 0.0
    for body in PLANETS:
        st = engine.compute_planet_state(body, t)
        assert st.velocity_au_per_day is not None
        assert st.position_au.magnitude() > 0
        bp = st.to_body_position()
        assert bp.velocity_au_per_day is not None
        assert bp.ephemeris_source.value == SOURCE_TAG


def test_vsop87_planet_position_delegates_to_compute_planet_state() -> None:
    backend = VSOP87Backend()
    assert backend.planet_position.__func__ is not None
    src = inspect.getsource(backend.planet_position)
    assert "compute_planet_state" in src


def test_engine_compute_state_uses_compute_planet_state(engine: CosmicEngine) -> None:
    t = 0.0
    with patch.object(engine, "compute_planet_state", wraps=engine.compute_planet_state) as spy:
        engine.compute_state(t)
    called = {c.args[0] for c in spy.call_args_list}
    assert called >= set(PLANETS) | {"earth"}


def test_kepler_planet_path_blocked() -> None:
    k = KeplerFallbackBackend()
    with pytest.raises(RuntimeError, match="production planetary pipeline"):
        k.planet_position("mars", 0.0)
    with pytest.raises(RuntimeError, match="production planetary pipeline"):
        k.compute_planet_state("mars", 0.0)


def test_direct_pipeline_matches_engine(engine: CosmicEngine) -> None:
    t = mayan_seconds_since_epoch(BLUE_MOON_2026.utc)
    for body in PLANETS:
        a = compute_vsop87b_planet_state(body, t)
        b = engine.compute_planet_state(body, t)
        assert abs(a.distance_au - b.distance_au) < 1e-12
        assert abs(a.position_au.x - b.position_au.x) < 1e-12
