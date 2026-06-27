"""Phase 12.5 — solar accuracy decomposition audits (no production changes)."""

from __future__ import annotations

import json

from COSMOLOGY.observatory.solar_accuracy_audit import (
    build_solar_accuracy_report,
    build_solar_phase12_5_summary,
)
from COSMOLOGY.observatory.solar_error_decomposition import build_solar_error_decomposition
from COSMOLOGY.observatory.solar_frame_audit import build_solar_frame_audit
from scripts.generate_phase12_5_audit import write_all_phase12_5_audits
from DATA.paths import paths


def test_solar_accuracy_report_historical_epochs():
    report = build_solar_accuracy_report()
    ids = {r["epoch_id"] for r in report["historical_per_epoch"]}
    for eid in ("epoch_1600", "j2000", "epoch_3000"):
        assert eid in ids
    assert report["historical_delta_lambda_deg"]["n"] >= 8


def test_error_decomposition_has_categories():
    decomp = build_solar_error_decomposition()
    cats = decomp["category_contributions_mean_deg"]
    assert "aberration_contribution_deg" in cats
    assert "precession_contribution_deg" in cats
    assert "nutation_contribution_deg" in cats
    assert decomp["estimated_percentage_breakdown"]["production_rms_delta_lambda_deg"] > 0


def test_frame_audit_identifies_j2000_output():
    frame = build_solar_frame_audit()
    assert frame["oracle_production_output"]["internal_frame_tag"] == "ECLIPTIC_J2000"
    assert "ECLIPTIC_OF_DATE" in frame["horizons_reference_frame"]


def test_summary_answers_three_questions():
    summary = build_solar_phase12_5_summary()
    assert summary["question_1_percentage_breakdown"]
    assert summary["question_2_largest_single_improvement_for_rms_below_0_03_deg"]
    assert summary["question_3_primary_limit"]["choice"] in ("A", "B", "C", "D")


def test_phase12_5_audit_artifacts_exist():
    write_all_phase12_5_audits()
    for name in (
        "solar_accuracy_report.json",
        "solar_error_decomposition.json",
        "solar_earth_dependency.json",
        "solar_frame_audit.json",
        "solar_apparent_pipeline.json",
        "solar_accuracy_history.json",
        "solar_phase12_5_summary.json",
    ):
        path = paths.audits / name
        assert path.is_file(), name
        data = json.loads(path.read_text(encoding="utf-8"))
        assert "generated_utc" in data
