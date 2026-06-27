"""Phase 17H.1 — Astronomy platform refinement tests (updated for 17H.1.3)."""

from __future__ import annotations

import pytest

from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.metadata import get_field_metadata
from COSMOLOGY.output.pipeline import build_live_output
from COSMOLOGY.time.j2000 import tt_seconds_since_j2000


@pytest.fixture
def engine() -> CosmicEngine:
    return CosmicEngine(VSOP87Backend())


@pytest.fixture
def t_sample() -> float:
    return tt_seconds_since_j2000(0.0) + 86400.0 * 365.25 * 12.0


@pytest.fixture
def astro(engine: CosmicEngine, t_sample: float):
    return build_live_output(engine, t_sample).view_model.observatory["astronomy"]


def test_structure_phase_17hb(astro: dict):
    assert astro["phase"] == "17H.D.4"
    assert astro["section_defaults"] == {}


def test_lunar_geocentric_order_and_no_motion_state(astro: dict):
    geo = astro["lunar"]["geocentric_frame"]
    assert "motion_state" not in geo
    keys = list(geo.keys())
    assert keys[:5] == [
        "phase_illumination",
        "coordinates",
        "orbital_nodes",
        "lunar_orbital_motion",
        "orbital_state",
    ]
    assert keys[-2:] == ["position", "velocity"]


def test_moon_not_in_helio_or_geo(astro: dict):
    assert "moon" not in astro["heliocentric"]["bodies"]
    assert "moon" not in astro["geocentric"]["bodies"]


def test_lunar_heliocentric_frame_excludes_observer_fields(astro: dict):
    helio = astro["lunar"]["heliocentric_frame"]
    assert "phase_illumination" not in helio
    assert "motion_state" not in helio
    assert "orbital_state" not in helio


def test_phase_angle_metadata():
    meta = get_field_metadata("phase_angle_deg")
    assert meta is not None
    assert "Sun and Moon" in meta["description"]
    assert "visible phase" in meta["interpretation"].lower()
    assert "illumination_percent" in meta["related_fields"]


def test_aspect_motion_metadata():
    exact = get_field_metadata("exact")
    assert exact is not None
    assert exact["short_description"] == "Exact Alignment"
    assert "applying" in exact["related_fields"]
    applying = get_field_metadata("applying")
    assert applying is not None
    assert "strengthening" in applying["interpretation"].lower()
    separating = get_field_metadata("separating")
    assert separating is not None
    assert "weakening" in separating["interpretation"].lower()
