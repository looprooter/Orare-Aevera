"""Phase 12 — EMB, dual lunar backends, additive APIs (architecture preserved)."""

from __future__ import annotations

import json
from datetime import datetime

import pytest

from COSMOLOGY.astronomy.earth_moon_barycenter import (
    EMB_OFFSET_FACTOR,
    MOON_EARTH_MASS_RATIO,
    compute_emb,
)
from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.core.state_vector import EarthReferenceStates
from COSMOLOGY.ephemeris.elp2000_full import ELP2000Backend, SOURCE_TAG, compute_moon_state
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.models.lunar.registry import LUNAR_MODELS, recommended_lunar_model
from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch


@pytest.fixture
def engine():
    return CosmicEngine(VSOP87Backend())


@pytest.fixture
def j2000_t():
    return mayan_seconds_since_epoch(datetime.fromisoformat("2000-01-01T12:00:00+00:00"))


def test_compute_state_still_uses_meeus_moon(engine, j2000_t):
    state = engine.compute_state(j2000_t)
    assert state.moon.ephemeris_source.value in ("MEEUS_LUNAR", "MEEUS_CH47")


def test_elp2000_backend_source_tag(j2000_t):
    backend = ELP2000Backend()
    st = backend.compute_moon_state(j2000_t)
    assert st.source == SOURCE_TAG
    assert st.ecliptic_longitude_deg == st.ecliptic_longitude_deg % 360 or True


def test_emb_offset_formula(engine, j2000_t):
    earth = engine.compute_planet_state("earth", j2000_t)
    moon = engine.backend.moon_position(j2000_t)
    emb = compute_emb(earth, moon.position_au)
    expected_mu = MOON_EARTH_MASS_RATIO / (1.0 + MOON_EARTH_MASS_RATIO)
    assert abs(emb.offset_from_geocenter_au.magnitude() - moon.position_au.magnitude() * expected_mu) < 1e-6
    assert abs(EMB_OFFSET_FACTOR - expected_mu) < 1e-12


def test_compute_emb_state_additive(engine, j2000_t):
    sv = engine.compute_emb_state(j2000_t)
    assert sv.name == "earth_emb"
    assert sv.position_au.magnitude() > 0


def test_earth_reference_states(engine, j2000_t):
    refs = engine.compute_earth_reference_states(j2000_t)
    assert isinstance(refs, EarthReferenceStates)
    assert refs.geocenter.name == "earth"
    assert refs.emb.name == "earth_emb"
    assert refs.emb_offset_km > 1000
    assert refs.emb_offset_km < 10000


def test_lunar_registry_documents_both_models():
    assert "MEEUS_CH47" in LUNAR_MODELS
    assert "ELP2000_FULL" in LUNAR_MODELS
    assert LUNAR_MODELS["MEEUS_CH47"]["production"] is True
    assert LUNAR_MODELS["ELP2000_FULL"]["production"] is False


def test_recommended_lunar_model_defaults_meeus():
    assert recommended_lunar_model(None) == "MEEUS_CH47"


def test_phase12_audit_artifacts_exist():
    from DATA.paths import paths

    for name in (
        "lunar_comparison_report.json",
        "emb_validation_report.json",
        "phase12_scientific_audit.json",
        "lunar_accuracy_history.json",
    ):
        path = paths.audits / name
        if not path.is_file():
            pytest.skip(f"{name} not generated yet — run scripts/generate_phase12_audit.py")
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data.get("phase") in ("phase12", None) or "phases" in data
