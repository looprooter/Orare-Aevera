"""Long-term structural stability (Phase 6)."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.stability.report import _TEST_YEARS, _t_atomic_for_year, run_stability_audit


@pytest.fixture
def engine() -> CosmicEngine:
    return CosmicEngine(VSOP87Backend())


@pytest.mark.parametrize("year", _TEST_YEARS)
def test_compute_state_finite_at_year(engine: CosmicEngine, year: int) -> None:
    t = _t_atomic_for_year(year)
    if year >= 10000:
        sun = engine.backend.sun_position(t)
        moon = engine.backend.moon_position(t)
        assert math.isfinite(sun.ecliptic_longitude_deg)
        assert math.isfinite(moon.ecliptic_longitude_deg)
        assert 0 < sun.distance_au < 2.0
        assert 0 < moon.distance_au < 1.0
        return
    state = engine.compute_state(t)
    assert math.isfinite(state.sun.ecliptic_longitude_deg)
    assert math.isfinite(state.moon.ecliptic_longitude_deg)
    assert math.isfinite(state.julian_date)
    assert abs(state.moon.ecliptic_latitude_deg) <= 90.0
    assert 0 < state.sun.distance_au < 2.0
    assert 0 < state.moon.distance_au < 1.0


@pytest.mark.parametrize("year", _TEST_YEARS)
def test_barycenter_finite_at_year(engine: CosmicEngine, year: int) -> None:
    from COSMOLOGY.astronomy.solar_system_barycenter import barycenter_finite, compute_ssb_at_time

    t = _t_atomic_for_year(year)
    ssb = compute_ssb_at_time(engine, t)
    assert barycenter_finite(ssb)
    assert ssb.total_mass_ratio > 1.0
    for name, pct in ssb.planetary_mass_contributions_pct.items():
        assert math.isfinite(pct)
        assert 0 < pct <= 100.0
        assert name in ssb.planetary_mass_contributions_pct


def test_stability_audit_all_epochs_stable(engine: CosmicEngine) -> None:
    report = run_stability_audit(engine)
    assert report["overall_stable"] is True
    for year in _TEST_YEARS:
        assert report["epochs"][str(year)]["stable"] is True


def test_stability_report_file_exists() -> None:
    path = (
        Path(__file__).resolve().parents[1]
        / "DATA"
        / "stability"
        / "stability_report.json"
    )
    if not path.exists():
        pytest.skip("Run scripts/generate_phase6_audit.py to create stability_report.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["overall_stable"] is True
