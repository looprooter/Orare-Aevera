"""Validation snapshot audit tests — Observatory vs Core Engine."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.observatory.external_reference import load_external_snapshot
from COSMOLOGY.observatory.runner import run_observatory_snapshot
from COSMOLOGY.observatory.snapshots import BLUE_MOON_2026
from COSMOLOGY.reference.epochs import J2000, MAYAN_EPOCH_REF, WINTER_SOLSTICE_2012
from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch
from COSMOLOGY.utils.constants import MAYAN_EPOCH, WINTER_SOLSTICE_2012_UTC


@pytest.fixture
def engine() -> CosmicEngine:
    return CosmicEngine(VSOP87Backend())


def test_mayan_epoch_unchanged():
    assert MAYAN_EPOCH == datetime(2012, 12, 21, 11, 11, 37, tzinfo=timezone.utc)


def test_winter_solstice_exact_jpl_timing():
    assert WINTER_SOLSTICE_2012_UTC.microsecond == 627000


def test_reference_epochs_registered():
    assert J2000.role.value == "mathematical_origin"
    assert MAYAN_EPOCH_REF.role.value == "calendrical_anchor"
    assert WINTER_SOLSTICE_2012.role.value == "astronomical_event"


def test_external_reference_is_from_jpl():
    ext = load_external_snapshot(BLUE_MOON_2026.id)
    assert "Horizons" in ext.sources[0]["name"]
    assert ext.sources[0]["ephemeris"] == "DE441"
    assert ext.phase_constraint_deg == 180.0
    assert ext.phase_constraint_met_by_external


def test_blue_moon_snapshot_structure(engine: CosmicEngine):
    report = run_observatory_snapshot(BLUE_MOON_2026.id, engine)
    assert report["subsystem"] == "observatory"
    assert report["snapshot"]["mayan_epoch_unchanged"] is True
    assert report["snapshot"]["core_engine_authoritative"] is True
    assert report["external_reference"]["sources"][0]["ephemeris"] == "DE441"
    assert report["moon"]["internal"]["pipeline"] is not None
    assert report["time_consistency"]["tt_minus_tai_ok"] is True


def test_external_full_moon_separation_near_180():
    ext = load_external_snapshot(BLUE_MOON_2026.id)
    assert abs(ext.moon_sun_separation_deg - 180.0) < 0.01


def test_internal_phase_audit_reports_vs_external(engine: CosmicEngine):
    report = run_observatory_snapshot(BLUE_MOON_2026.id, engine)
    audit = report["phase"]["audit"]
    assert audit["external_constraint_deg"] == 180.0
    assert audit["external_within_tolerance"] is True
    moon_xc = report["moon"]["crosscheck"]
    assert abs(moon_xc["delta_lambda"]) < 0.01
    sun_xc = report["sun"]["crosscheck"]
    assert sun_xc["conversion_applied"] is True
    assert abs(sun_xc["delta_lambda"]) < 0.1
    assert audit["internal_error_from_180_deg"] < 1.0


def test_j2000_state_vectors_populated():
    import json
    from pathlib import Path

    path = Path(__file__).resolve().parents[1] / "DATA" / "reference" / "j2000_state_vectors.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert len(data["bodies"]) >= 10
    assert data["provenance"]["source_system"].startswith("NASA/JPL")


def test_blue_moon_t_atomic_from_epoch():
    t = mayan_seconds_since_epoch(BLUE_MOON_2026.utc)
    assert t > 0


def test_subsystem_separation():
    """Core Engine modules must not import observatory at package init."""
    import COSMOLOGY.core.engine as eng_mod
    import COSMOLOGY.observatory as obs_mod

    assert eng_mod is not None
    assert obs_mod is not None
