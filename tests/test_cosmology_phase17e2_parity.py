"""Phase 17E.2 — human-scale parity and completeness tests."""

from __future__ import annotations

import pytest

from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.output.derived.builder import build_derived_metrics
from COSMOLOGY.output.derived.human_units import DEG_PER_DAY_TO_ARCSEC_PER_HOUR, KM_PER_AU
from COSMOLOGY.output.direct.collector import collect_direct_metrics
from COSMOLOGY.output.pipeline import build_live_output
from COSMOLOGY.time.j2000 import tt_seconds_since_j2000


@pytest.fixture
def engine() -> CosmicEngine:
    return CosmicEngine(VSOP87Backend())


@pytest.fixture
def t_sample() -> float:
    return tt_seconds_since_j2000(0.0) + 86400.0 * 365.25 * 12.0


def test_orbital_earth_longitude_rate_arcsec(engine: CosmicEngine, t_sample: float):
    derived = build_derived_metrics(collect_direct_metrics(engine, t_sample))
    earth = derived.orbital["earth"]
    assert "longitude_rate_deg_per_day" in earth
    assert earth["longitude_rate_deg_per_day"] is not None
    assert "longitude_rate_arcsec_per_hour" in earth
    rate = float(earth["longitude_rate_deg_per_day"])
    assert earth["longitude_rate_arcsec_per_hour"] == pytest.approx(
        rate * DEG_PER_DAY_TO_ARCSEC_PER_HOUR, rel=1e-9
    )


def test_orbital_earth_angular_rate_metadata(engine: CosmicEngine, t_sample: float):
    derived = build_derived_metrics(collect_direct_metrics(engine, t_sample))
    earth = derived.orbital["earth"]
    assert earth["unit_family"] == "angular_rate"
    assert earth["canonical_unit"] == "deg/day"
    assert earth["derived_units"] == ["arcsec/hour"]


def test_heliocentric_human_contains_moon(engine: CosmicEngine, t_sample: float):
    derived = build_derived_metrics(collect_direct_metrics(engine, t_sample))
    assert "moon" in derived.heliocentric_human


def test_heliocentric_moon_distance_fields(engine: CosmicEngine, t_sample: float):
    moon = build_derived_metrics(collect_direct_metrics(engine, t_sample)).heliocentric_human[
        "moon"
    ]
    assert moon["name"] == "moon"
    assert moon["distance_au"] > 0.0
    assert moon["distance_km"] == pytest.approx(moon["distance_au"] * KM_PER_AU, rel=1e-9)
    assert moon["distance_million_km"] == pytest.approx(moon["distance_km"] / 1e6, rel=1e-9)
    assert moon["unit_family"] == "distance"


def test_heliocentric_moon_cartesian_km(engine: CosmicEngine, t_sample: float):
    pos = build_derived_metrics(collect_direct_metrics(engine, t_sample)).heliocentric_human[
        "moon"
    ]["position_au"]
    for comp in ("x", "y", "z"):
        assert f"{comp}_km" in pos
        assert pos[f"{comp}_km"] == pytest.approx(pos[comp] * KM_PER_AU, rel=1e-9)


def test_heliocentric_moon_velocity_km(engine: CosmicEngine, t_sample: float):
    moon = build_derived_metrics(collect_direct_metrics(engine, t_sample)).heliocentric_human[
        "moon"
    ]
    assert moon["velocity_km_per_day"] is not None
    assert moon["velocity_km_per_s"] is not None
    vel = moon["velocity_au_per_day"]
    assert vel is not None
    for axis in ("x", "y", "z"):
        label = {"x": "vx", "y": "vy", "z": "vz"}[axis]
        assert vel[f"{label}_km_per_day"] == pytest.approx(
            vel[axis] * KM_PER_AU, rel=1e-9
        )
        assert vel[f"{label}_km_per_s"] == pytest.approx(
            vel[axis] * KM_PER_AU / 86400.0, rel=1e-9
        )


def test_heliocentric_moon_schema_fields(engine: CosmicEngine, t_sample: float):
    moon = build_derived_metrics(collect_direct_metrics(engine, t_sample)).heliocentric_human[
        "moon"
    ]
    for key in (
        "ecliptic_longitude_deg",
        "ecliptic_latitude_deg",
        "ra_deg",
        "dec_deg",
        "position_au",
        "velocity_au_per_day",
        "speed_au_per_day",
        "frame",
        "center",
        "ephemeris_source",
        "source",
        "method",
        "state_vector",
    ):
        assert key in moon
    assert moon["center"] == "heliocentric"
    assert moon["method"] == "earth_heliocentric_plus_moon_geocentric"


def test_developer_observatory_heliocentric_moon_path(engine: CosmicEngine, t_sample: float):
    vm = build_live_output(engine, t_sample).view_model
    moon = vm.observatory["developer"]["heliocentric_states"]["moon"]
    assert "distance_km" in moon
    assert "velocity_km_per_s" in moon
    assert moon["position_au"]["x_km"] > 0.0 or moon["position_au"]["x_km"] < 0.0
