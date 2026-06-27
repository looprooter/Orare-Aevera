"""Phase 12.3 — ELP scientific closure audit (no production changes)."""

from __future__ import annotations

import json

from COSMOLOGY.models.lunar.registry import (
    load_lunar_recommendation_audit,
    recommended_lunar_model,
)
from COSMOLOGY.observatory.elp_closure_audit import (
    build_elp_closure_report,
    build_elp_readiness_assessment,
    build_lunar_model_recommendation,
)
from scripts.generate_phase12_3_audit import write_all_phase12_3_audits
from DATA.paths import paths


def test_closure_report_answers_scientifically_valid():
    report = build_elp_closure_report()
    assert report["closure_statement"]["is_oracle_elp_implementation_scientifically_valid"]["answer"] == "YES"
    assert report["closure_statement"]["does_elp_outperform_meeus_for_production"]["answer"] == "NO"
    assert report["closure_statement"]["is_further_elp_investigation_required_before_calendar"]["answer"] == "NO"


def test_readiness_meeus_production_elp_research():
    readiness = build_elp_readiness_assessment()
    assert readiness["models"]["MEEUS_CH47"]["category"] == "PRODUCTION"
    assert readiness["models"]["ELP2000_FULL"]["category"] == "RESEARCH_ONLY"
    assert readiness["models"]["MEEUS_CH47"]["production_suitability"] is True
    assert readiness["models"]["ELP2000_FULL"]["production_suitability"] is False


def test_lunar_model_recommendation_statement():
    rec = build_lunar_model_recommendation()
    assert rec["recommended_model"] == "MEEUS_CH47"
    assert "not because ELP failed implementation validation" in rec["statement"]


def test_recommended_lunar_model_uses_closure_audit():
    write_all_phase12_3_audits()
    assert recommended_lunar_model() == "MEEUS_CH47"
    audit = load_lunar_recommendation_audit()
    assert audit is not None
    assert recommended_lunar_model(audit) == "MEEUS_CH47"


def test_recommended_lunar_model_defaults_without_audit():
    assert recommended_lunar_model(None) == "MEEUS_CH47"


def test_phase12_3_audit_artifacts_exist():
    write_all_phase12_3_audits()
    for name in (
        "elp_closure_report.json",
        "elp_readiness_assessment.json",
        "lunar_model_recommendation.json",
    ):
        path = paths.audits / name
        assert path.is_file(), name
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data.get("phase") == "phase12.3"
        assert "generated_utc" in data


def test_closure_resolved_risks_documented():
    report = build_elp_closure_report()
    resolved = report["resolved_scientific_risks"]["resolved"]
    assert any("IMCCE parity" in r for r in resolved)
    assert len(report["resolved_scientific_risks"]["unresolved_non_blocking"]) >= 2
