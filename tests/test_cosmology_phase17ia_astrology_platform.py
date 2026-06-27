"""Phase 17I.A — Astrology platform curation tests."""

from __future__ import annotations

import pytest

from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.output.pipeline import build_live_output
from COSMOLOGY.output.view_model.astrology_sections import build_astrology_platform
from COSMOLOGY.time.j2000 import tt_seconds_since_j2000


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


def test_astrology_platform_structure(engine: CosmicEngine, t_sample: float):
    astro = build_live_output(engine, t_sample).view_model.observatory["astrology"]
    assert astro["platform"] == "astrology"
    assert astro["phase"] == "17I.B"
    for section in (
        "mayan_atomic",
        "heliocentric",
        "geocentric",
        "lunar",
        "aspects",
        "earth_orientation",
    ):
        assert section in astro
    assert "screening" not in astro


def test_astrology_mayan_atomic_pruned(engine: CosmicEngine, t_sample: float):
    live = build_live_output(engine, t_sample)
    mayan = live.view_model.observatory["astrology"]["mayan_atomic"]
    assert "ast_mayan_atomic_s" in mayan
    assert "utc_iso" in mayan
    assert "ast_oracle_calendar" in mayan
    assert "julian_date" not in mayan
    assert "tt_seconds_since_j2000" not in mayan


def test_astrology_removes_cartesian_and_arcsec(engine: CosmicEngine, t_sample: float):
    astro = build_live_output(engine, t_sample).view_model.observatory["astrology"]
    keys = _walk_keys(astro)
    assert "position" not in keys
    assert "iau_precession_angles" not in keys
    assert "since_j2000_deg" not in keys
    assert "since_mayan_epoch_rad" not in keys
    assert not any("arcsec" in k for k in keys)
    assert "ra_deg" not in keys
    assert "dec_deg" not in keys
    assert "components_au_per_day" not in keys
    assert "components_km_per_s" not in keys
    assert "components_km_per_day" not in keys


def test_astrology_keeps_interpretive_quantities(engine: CosmicEngine, t_sample: float):
    astro = build_live_output(engine, t_sample).view_model.observatory["astrology"]
    keys = _walk_keys(astro)
    assert "ecliptic_longitude_deg" in keys
    assert "since_mayan_epoch_deg" in keys
    assert "sidereal_reference_frames" in keys
    assert "phase_angle_deg" in keys
    assert "ascending_node_deg" in keys


def test_astrology_smaller_than_astronomy(engine: CosmicEngine, t_sample: float):
    live = build_live_output(engine, t_sample)
    assert len(_walk_keys(live.view_model.observatory["astrology"])) < len(
        _walk_keys(live.view_model.observatory["astronomy"])
    )


def test_derived_screening_retained_for_developer(engine: CosmicEngine, t_sample: float):
    live = build_live_output(engine, t_sample)
    dev = live.view_model.observatory["developer"]
    assert "eclipse_screening" in dev
    assert live.derived.screening["eclipse_screening"]["solar_eclipse_candidate"] in (
        True,
        False,
    )
    assert live.derived.screening["syzygy"]["new_moon_approx"] in (True, False)
    astrology = build_astrology_platform(live.view_model.observatory["astronomy"])
    assert "screening" not in astrology
