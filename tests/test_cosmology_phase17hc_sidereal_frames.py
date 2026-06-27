"""Phase 17H.C — Sidereal reference frames and presentation tests."""

from __future__ import annotations

import pytest

from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.metadata import get_field_metadata
from COSMOLOGY.output.pipeline import build_live_output
from COSMOLOGY.output.view_model.sidereal_frames import build_sidereal_reference_frames
from COSMOLOGY.time.j2000 import tt_seconds_since_j2000
from COSMOLOGY.utils.math import normalize_degrees


@pytest.fixture
def engine() -> CosmicEngine:
    return CosmicEngine(VSOP87Backend())


@pytest.fixture
def t_sample() -> float:
    return tt_seconds_since_j2000(0.0) + 86400.0 * 365.25 * 12.0


@pytest.fixture
def live(engine: CosmicEngine, t_sample: float):
    return build_live_output(engine, t_sample)


def test_phase_17hc(live):
    astro = live.view_model.observatory["astronomy"]
    assert astro["phase"] == "17H.D.4"


def test_sidereal_reference_frames_in_astronomy(live):
    eo = live.view_model.observatory["astronomy"]["earth_orientation"]
    assert "sidereal_reference_frames" in eo
    frames = eo["sidereal_reference_frames"]
    for frame_id in ("fagan_bradley", "lahiri", "raman", "krishnamurti", "yukteswar"):
        assert frame_id in frames
        entry = frames[frame_id]
        assert "reference_origin" in entry
        assert "reference_star" in entry
        assert "reference_epoch_label" in entry
        assert "current_ayanamsha_deg" in entry


def test_sidereal_ayanamsha_is_offset_from_precession(live):
    precession = live.direct.orientation["precession_since_j2000_deg"]
    frames = live.view_model.observatory["astronomy"]["earth_orientation"][
        "sidereal_reference_frames"
    ]
    lahiri = frames["lahiri"]["current_ayanamsha_deg"]
    expected = build_sidereal_reference_frames(precession)["lahiri"]["current_ayanamsha_deg"]
    assert lahiri == pytest.approx(expected)
    assert lahiri == pytest.approx(
        normalize_degrees(float(precession) + 23.0 + 51.0 / 60.0 + 22.0 / 3600.0)
    )


def test_developer_includes_sidereal_frames(live):
    dev_eo = live.view_model.observatory["developer"]["earth_orientation"]
    assert "sidereal_reference_frames" in dev_eo
    assert "precession_since_j2000_deg" in dev_eo


def test_lahiri_metadata_all_platforms():
    meta = get_field_metadata("ayanamsha_lahiri_deg")
    assert meta is not None
    assert "astrology" in meta["visible_in"]
    assert "astronomy" in meta["visible_in"]


def test_earth_orientation_order(live):
    keys = list(live.view_model.observatory["astronomy"]["earth_orientation"].keys())
    assert keys[-1] == "sidereal_reference_frames"
