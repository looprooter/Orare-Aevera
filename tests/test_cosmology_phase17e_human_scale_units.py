"""Phase 17E — human-scale unit derivation tests."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.output.derived.builder import build_derived_metrics
from COSMOLOGY.output.derived.human_units import KM_PER_AU, append_distance_au_fields
from COSMOLOGY.output.direct.collector import collect_direct_metrics
from COSMOLOGY.output.pipeline import build_live_output
from COSMOLOGY.time.j2000 import tt_seconds_since_j2000


@pytest.fixture
def engine() -> CosmicEngine:
    return CosmicEngine(VSOP87Backend())


@pytest.fixture
def t_sample() -> float:
    return tt_seconds_since_j2000(0.0) + 86400.0 * 365.25 * 12.0


def test_direct_metrics_unchanged_by_human_scale(engine: CosmicEngine, t_sample: float):
    direct_before = collect_direct_metrics(engine, t_sample)
    direct_after = collect_direct_metrics(engine, t_sample)
    assert direct_before == direct_after
    assert direct_before.moon.distance_au == direct_after.moon.distance_au


def test_moon_distance_human_scale(engine: CosmicEngine, t_sample: float):
    direct = collect_direct_metrics(engine, t_sample)
    derived = build_derived_metrics(direct)
    moon = derived.lunar
    assert moon["distance_au"] == direct.moon.distance_au
    assert moon["distance_km"] == pytest.approx(direct.moon.distance_au * KM_PER_AU, rel=1e-9)
    assert moon["distance_million_km"] == pytest.approx(moon["distance_km"] / 1e6, rel=1e-9)
    assert moon["unit_family"] == "distance"
    assert moon["illumination_percent"] == pytest.approx(moon["illumination_fraction"] * 100.0)


def test_heliocentric_human_position_km(engine: CosmicEngine, t_sample: float):
    derived = build_derived_metrics(collect_direct_metrics(engine, t_sample))
    earth = derived.heliocentric_human["earth"]
    pos = earth["position_au"]
    assert "x_km" in pos
    assert pos["x_km"] == pytest.approx(pos["x"] * KM_PER_AU, rel=1e-9)


def test_motion_longitude_rate_arcsec_per_hour(engine: CosmicEngine, t_sample: float):
    derived = build_derived_metrics(collect_direct_metrics(engine, t_sample))
    mars = derived.motion.get("mars")
    assert mars is not None
    rate = mars["heliocentric_longitude_rate_deg_per_day"]
    assert mars["heliocentric_longitude_rate_arcsec_per_hour"] == pytest.approx(
        rate * 150.0, rel=1e-9
    )


def test_geocentric_velocity_km_per_s(engine: CosmicEngine, t_sample: float):
    derived = build_derived_metrics(collect_direct_metrics(engine, t_sample))
    mars = derived.geocentric_bodies["mars"]
    vel = mars["velocity_au_per_day"]
    assert vel is not None
    assert "vx_km_per_s" in vel
    assert vel["vx_km_per_s"] == pytest.approx(vel["x"] * KM_PER_AU / 86400.0, rel=1e-9)


def test_developer_platform_receives_human_fields(engine: CosmicEngine, t_sample: float):
    vm = build_live_output(engine, t_sample).view_model
    dev = vm.observatory["developer"]
    assert "distance_km" in dev["heliocentric_states"]["earth"]
    assert "distance_km" in dev["lunar_metrics"]
    assert "distance_km" in dev["orbital_metrics"]["earth"]


def test_human_units_layer_purity():
    path = Path(__file__).resolve().parents[1] / "COSMOLOGY" / "output" / "derived" / "human_units.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            mod = node.module
            assert not mod.startswith("COSMOLOGY.core"), mod
            assert not mod.startswith("COSMOLOGY.ephemeris"), mod
            assert not mod.startswith("COSMOLOGY.astronomy"), mod


def test_append_distance_deterministic():
    a = {"distance_au": 1.52}
    b = {"distance_au": 1.52}
    append_distance_au_fields(a)
    append_distance_au_fields(b)
    assert a == b
