"""Phase 17H — Astronomy platform curation tests (updated for 17H.1.2)."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.output.pipeline import build_live_output
from COSMOLOGY.output.view_model.astronomy_sections import (
    GEO_BODIES,
    HELIO_BODIES,
    build_astronomy_platform,
)
from COSMOLOGY.time.j2000 import tt_seconds_since_j2000

_EXCLUDED_KEYS = frozenset(
    {
        "unit_family",
        "canonical_unit",
        "derived_units",
        "jd_audit",
        "diagnostics",
        "pipeline",
        "frame",
        "center",
        "method",
        "state_vector",
    }
)


@pytest.fixture
def engine() -> CosmicEngine:
    return CosmicEngine(VSOP87Backend())


@pytest.fixture
def t_sample() -> float:
    return tt_seconds_since_j2000(0.0) + 86400.0 * 365.25 * 12.0


def _walk_keys(obj: object) -> set[str]:
    keys: set[str] = set()
    if isinstance(obj, dict):
        keys.update(obj.keys())
        for v in obj.values():
            keys |= _walk_keys(v)
    elif isinstance(obj, list):
        for item in obj:
            keys |= _walk_keys(item)
    return keys


def test_astronomy_platform_structure(engine: CosmicEngine, t_sample: float):
    astro = build_live_output(engine, t_sample).view_model.observatory["astronomy"]
    assert astro["platform"] == "astronomy"
    for section in (
        "mayan_atomic",
        "heliocentric",
        "geocentric",
        "lunar",
        "aspects",
        "earth_orientation",
    ):
        assert section in astro
    assert "solar_system" not in astro
    assert "orbital" not in astro
    assert "motion" not in astro


def test_moon_only_in_lunar_module(engine: CosmicEngine, t_sample: float):
    astro = build_live_output(engine, t_sample).view_model.observatory["astronomy"]
    assert "moon" not in astro["heliocentric"]["bodies"]
    assert "moon" not in astro["geocentric"]["bodies"]
    assert "geocentric_frame" in astro["lunar"]
    assert "heliocentric_frame" in astro["lunar"]


def test_geocentric_rates_present(engine: CosmicEngine, t_sample: float):
    mars = build_live_output(engine, t_sample).view_model.observatory["astronomy"][
        "geocentric"
    ]["bodies"]["mars"]
    assert "longitude_arcsec_per_hour" in mars["apparent_motion"]
    assert "km_per_day" in mars["distance_rates"]
    assert mars["motion_state"]["retrograde"] is not None
    assert "ecliptic" in mars["apparent_coordinates"]


def test_heliocentric_earth_angular_rate_in_body(engine: CosmicEngine, t_sample: float):
    earth = build_live_output(engine, t_sample).view_model.observatory["astronomy"][
        "heliocentric"
    ]["bodies"]["earth"]
    assert "longitude_arcsec_per_hour" in earth["ecliptic_rates"]
    assert "distance_km" in earth["distance"]
    assert list(earth.keys())[0] == "coordinates"


def test_excludes_metadata_and_diagnostics(engine: CosmicEngine, t_sample: float):
    live = build_live_output(engine, t_sample)
    astro = live.view_model.observatory["astronomy"]
    all_keys = _walk_keys(astro)
    assert not _EXCLUDED_KEYS & all_keys
    assert "diagnostics" not in astro


def test_astronomy_is_smaller_than_developer(engine: CosmicEngine, t_sample: float):
    live = build_live_output(engine, t_sample)
    assert len(_walk_keys(live.view_model.observatory["astronomy"])) < len(
        _walk_keys(live.view_model.observatory["developer"])
    )


def test_all_heliocentric_bodies_curated(engine: CosmicEngine, t_sample: float):
    helio = build_live_output(engine, t_sample).view_model.observatory["astronomy"][
        "heliocentric"
    ]["bodies"]
    assert "sun" not in helio
    assert "moon" not in helio
    for name in HELIO_BODIES:
        assert name in helio


def test_astronomy_sections_module_purity():
    path = (
        Path(__file__).resolve().parents[1]
        / "COSMOLOGY"
        / "output"
        / "view_model"
        / "astronomy_sections.py"
    )
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            mod = node.module
            assert not mod.startswith("COSMOLOGY.core"), mod
            assert not mod.startswith("COSMOLOGY.ephemeris"), mod


def test_build_astronomy_platform_direct(engine: CosmicEngine, t_sample: float):
    live = build_live_output(engine, t_sample)
    astro = build_astronomy_platform(
        time_scales=live.direct.time,
        julian_date=live.direct.julian_date,
        tt_seconds_since_j2000=live.direct.tt_seconds_since_j2000,
        ast_mayan_atomic_s=live.direct.t,
        orientation=live.direct.orientation,
        derived=live.derived,
    )
    assert len(astro["geocentric"]["bodies"]) == len(GEO_BODIES)
    assert "moon" not in astro["geocentric"]["bodies"]
