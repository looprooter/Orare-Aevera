"""Phase 13 — COSMOLOGY scientific closure and certification (no production changes)."""

from __future__ import annotations

import json

from COSMOLOGY.models.lunar.registry import recommended_lunar_model
from COSMOLOGY.observatory.cosmology_closure_audit import (
    build_cosmology_capabilities,
    build_cosmology_closure_report,
    build_cosmology_error_envelope,
    write_all_cosmology_closure_audits,
)
from DATA.paths import REPO_ROOT, paths


def test_closure_report_status_and_recommendations():
    report = build_cosmology_closure_report()
    assert report["cosmology_status"] == "SCIENTIFICALLY_MATURE"
    assert report["planetary_status"] == "COMPLETE"
    assert report["solar_status"] == "COMPLETE"
    assert report["lunar_status"] == "COMPLETE"
    assert report["barycentric_status"] == "COMPLETE"
    assert report["validation_status"] == "COMPLETE"
    assert report["recommended_lunar_model"] == "MEEUS_CH47"
    assert report["recommended_planetary_model"] == "VSOP87B"
    assert report["recommended_barycentric_model"] == "MASS_WEIGHTED_SSB"
    assert report["recommended_solar_model"] == "EARTH_DERIVED_GEOCENTRIC"
    assert report["ready_for_calendar"] is True
    assert report["development_cycle_closed"] is True


def test_architecture_certification_no_cross_layer_violations():
    report = build_cosmology_closure_report()
    arch = report["architecture_certification"]
    assert arch["observatory_modifies_engine"] is False
    assert arch["cross_layer_violations"] == "None documented"
    assert "physical" in arch["COSMOLOGY_role"].lower()
    assert "symbolic" in arch["CALENDAR_role"].lower()


def test_capabilities_lists_production_and_research():
    caps = build_cosmology_capabilities()
    prod_ids = {c["id"] for c in caps["production_capabilities"]}
    assert "compute_state" in prod_ids
    assert "compute_ssb" in prod_ids
    assert "moon_position" in prod_ids
    research_ids = {c["id"] for c in caps["research_only_capabilities"]}
    assert "ELP2000_FULL" in research_ids
    assert "Horizons DE441 import or calibration" in caps["explicitly_not_production"]


def test_error_envelope_aggregates_domains():
    envelope = build_cosmology_error_envelope()
    assert "planetary_envelope" in envelope
    assert "lunar_envelope" in envelope
    assert "solar_envelope" in envelope
    assert "barycentric_envelope" in envelope
    moon = envelope["lunar_envelope"]["drift_grid"]["delta_lambda_deg"]
    assert moon["rms"] == 0.005472979060349888
    bary = envelope["barycentric_envelope"]["sun_at_ssb_j2000"]
    assert bary["position_error_km"] == 116.31057780567377


def test_recommended_lunar_model_unchanged():
    assert recommended_lunar_model() == "MEEUS_CH47"


def test_phase13_audit_artifacts_exist():
    write_all_cosmology_closure_audits()
    for name in (
        "cosmology_closure_report.json",
        "cosmology_capabilities.json",
        "cosmology_error_envelope.json",
    ):
        path = paths.audits / name
        assert path.is_file(), name
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data.get("phase") == "phase13"
        assert "generated_utc" in data


def test_closure_documentation_files_exist():
    for name in (
        "COSMOLOGY_SCIENTIFIC_STATUS.md",
        "COSMOLOGY_VALIDATED_RANGE.md",
        "COSMOLOGY_LIMITATIONS.md",
        "COSMOLOGY_MODEL_REGISTRY.md",
    ):
        path = REPO_ROOT / "docs" / name
        assert path.is_file(), name
        text = path.read_text(encoding="utf-8")
        assert len(text) > 500
