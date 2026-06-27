"""Phase 17B — COSMOLOGY live output pipeline tests."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.output.derived.builder import build_derived_metrics
from COSMOLOGY.output.direct.collector import collect_direct_metrics
from COSMOLOGY.output.pipeline import build_live_output, live_output_to_dict
from COSMOLOGY.time.j2000 import tt_seconds_since_j2000


@pytest.fixture
def engine() -> CosmicEngine:
    return CosmicEngine(VSOP87Backend())


@pytest.fixture
def t_sample() -> float:
    return tt_seconds_since_j2000(0.0) + 86400.0 * 365.25 * 12.0


def test_direct_metrics_exhaustive(engine: CosmicEngine, t_sample: float):
    direct = collect_direct_metrics(engine, t_sample)
    assert direct.t == t_sample
    assert direct.sun.velocity_au_per_day is not None
    assert direct.moon.velocity_au_per_day is not None
    assert len(direct.planets) == 7
    assert "solar_system_barycenter" in direct.additive or "solar_system_barycenter_error" in direct.additive
    assert direct.lunar_pipeline["mean_elongation_deg"] is not None


def test_derived_metrics_pure_no_engine_imports():
    builder_path = Path(__file__).resolve().parents[1] / "COSMOLOGY" / "output" / "derived" / "builder.py"
    tree = ast.parse(builder_path.read_text(encoding="utf-8"))
    forbidden = {
        "CosmicEngine",
        "compute_state",
        "EphemerisBackend",
        "VSOP87Backend",
    }
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            mod = node.module
            assert not mod.startswith("COSMOLOGY.core"), f"derived imports {mod}"
            assert not mod.startswith("COSMOLOGY.ephemeris"), f"derived imports {mod}"
            assert not mod.startswith("COSMOLOGY.astronomy"), f"derived imports {mod}"
            assert not mod.startswith("CALENDAR"), f"derived imports {mod}"
        if isinstance(node, ast.Name) and node.id in forbidden:
            raise AssertionError(f"derived builder references forbidden name {node.id}")


def test_derived_metrics_deterministic(engine: CosmicEngine, t_sample: float):
    direct = collect_direct_metrics(engine, t_sample)
    a = build_derived_metrics(direct)
    b = build_derived_metrics(direct)
    assert a == b


def test_derived_geocentric_vector_difference(engine: CosmicEngine, t_sample: float):
    direct = collect_direct_metrics(engine, t_sample)
    derived = build_derived_metrics(direct)
    mars = derived.geocentric_bodies["mars"]
    assert mars["center"] == "geocentric"
    assert mars["distance_au"] > 0.0
    assert "ecliptic_longitude_deg" in mars
    assert "separation_from_sun_deg" in mars


def test_derived_pair_aspects_all_bodies(engine: CosmicEngine, t_sample: float):
    direct = collect_direct_metrics(engine, t_sample)
    derived = build_derived_metrics(direct)
    # C(9,2) = 36 body pairs
    assert len(derived.pair_aspects) == 36
    sample = derived.pair_aspects[0]
    assert "nearest_aspect" in sample
    assert "orb_deg" in sample
    assert "applying" in sample
    assert len(derived.aspects) == 36 * 5


def test_observatory_sections(engine: CosmicEngine, t_sample: float):
    vm = build_live_output(engine, t_sample).view_model
    obs = vm.observatory
    assert "developer" in obs
    assert "astronomy" in obs
    assert "astrology" in obs
    dev = obs["developer"]
    assert "live_time" in dev
    assert "heliocentric_states" in dev
    assert "geocentric_states" in dev
    assert "aspects_and_separations" in dev
    assert "barycentric_systems" in dev
    assert dev["section_defaults"] == {}
    assert obs["astronomy"]["platform"] == "astronomy"
    assert "mayan_atomic" in obs["astronomy"]
    assert "heliocentric" in obs["astronomy"]
    assert "geocentric" in obs["astronomy"]
    assert "lunar" in obs["astronomy"]
    assert "aspects" in obs["astronomy"]
    assert "earth_orientation" in obs["astronomy"]
    assert "motion" not in obs["astronomy"]
    assert "moon" not in obs["astronomy"]["heliocentric"]["bodies"]
    assert obs["astrology"]["platform"] == "astrology"
    assert obs["astrology"]["phase"] == "17I.B"
    assert "mayan_atomic" in obs["astrology"]
    assert "heliocentric" in obs["astrology"]
    assert "geocentric" in obs["astrology"]
    assert "lunar" in obs["astrology"]
    assert "aspects" in obs["astrology"]
    assert "earth_orientation" in obs["astrology"]
    assert "screening" not in obs["astrology"]
    assert "sections" not in obs["astrology"]
    assert "eclipse_screening" in obs["developer"]


def test_live_pipeline_layers(engine: CosmicEngine, t_sample: float):
    out = build_live_output(engine, t_sample)
    assert out.direct.t == t_sample
    assert out.derived.lunar["illumination_percent"] is not None
    assert out.view_model.meta["engine"] == "cosmology_v1"
    payload = live_output_to_dict(out, include_direct=True, include_derived=True)
    assert payload["view_model"]["layer"] == "view_model"
    assert payload["direct_metrics"]["layer"] == "direct_metrics"
    assert payload["derived_metrics"]["layer"] == "derived_metrics"
    assert payload["architecture"]["no_crossover"] is True


def test_view_model_no_engine_calls(engine: CosmicEngine, t_sample: float):
    vm = build_live_output(engine, t_sample).view_model
    assert vm.sun["ecliptic"]["longitude_deg"] is not None
    assert "retrograde_planets" in vm.motion
    assert isinstance(vm.aspects["all"], list)
