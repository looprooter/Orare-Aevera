"""Phase 17H.B — Earth orientation expansion and lunar nodes tests."""

from __future__ import annotations

import math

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


def test_phase_17hb(astro: dict):
    assert astro["phase"] == "17H.D.4"


def test_earth_orientation_expanded(astro: dict):
    eo = astro["earth_orientation"]
    assert list(eo.keys()) == [
        "obliquity",
        "nutation",
        "precession",
        "iau_precession_angles",
        "sidereal_reference_frames",
    ]
    assert "obliquity_mean_deg" in eo["obliquity"]
    assert "obliquity_true_deg" in eo["obliquity"]
    assert "nutation_longitude_deg" in eo["nutation"]
    assert "nutation_obliquity_deg" in eo["nutation"]
    assert "since_j2000_deg" in eo["precession"]
    assert "since_mayan_epoch_rad" in eo["precession"]
    mayan_deg = eo["precession"]["since_mayan_epoch_deg"]
    mayan_rad = eo["precession"]["since_mayan_epoch_rad"]
    assert mayan_deg == pytest.approx(math.degrees(float(mayan_rad)), rel=1e-9)
    assert "zeta_arcsec" in eo["iau_precession_angles"]
    assert "z_arcsec" in eo["iau_precession_angles"]
    assert "theta_arcsec" in eo["iau_precession_angles"]


def test_lunar_orbital_nodes(astro: dict):
    geo = astro["lunar"]["geocentric_frame"]
    assert "orbital_nodes" in geo
    nodes = geo["orbital_nodes"]
    assert "ascending_node_deg" in nodes
    assert "descending_node_deg" in nodes
    keys = list(geo.keys())
    assert keys.index("orbital_nodes") == keys.index("coordinates") + 1


def test_orientation_metadata_astronomy_visible():
    for field_id in (
        "precession_since_j2000_deg",
        "precession_angle_zeta_arcsec",
        "nutation_longitude_deg",
    ):
        meta = get_field_metadata(field_id)
        assert meta is not None
        assert "astronomy" in meta["visible_in"]


def test_lunar_nodes_metadata_all_platforms():
    asc = get_field_metadata("ascending_node_deg")
    assert asc is not None
    assert asc["short_description"] == "Ascending Node ☊"
    assert "astrology" in asc["visible_in"]
