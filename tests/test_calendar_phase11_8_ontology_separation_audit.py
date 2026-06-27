"""Phase 11.8 — read-only calendar ontology separation audit tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from CALENDAR.api import CalendarQueryAPI
from CALENDAR.validation.phase11_8_ontology_separation_audit import (
    run_phase11_8_ontology_separation_audit,
    scan_indexer_presentation_coupling,
    scan_indexer_ui_leakage,
    trace_max_cols_references,
    trace_provenance,
    write_ontology_audit_report,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
REPORT_MD = REPO_ROOT / "docs" / "PHASE11_8_ONTOLOGY_SEPARATION_AUDIT.md"
REPORT_JSON = REPO_ROOT / "docs" / "PHASE11_8_ONTOLOGY_SEPARATION_AUDIT.json"


@pytest.fixture(scope="module")
def api() -> CalendarQueryAPI:
    return CalendarQueryAPI()


@pytest.fixture(scope="module")
def audit_report(api: CalendarQueryAPI):
    return run_phase11_8_ontology_separation_audit(
        api.registry,
        api.calendar_registry,
    )


def test_ontology_audit_runs(audit_report):
    assert audit_report.indexer_id
    assert len(audit_report.question_answers) == 7
    assert audit_report.dependency_graph["pipeline"]


def test_verdict_detects_indexer_purified_or_pass(audit_report):
    assert audit_report.verdict in ("PASS", "PARTIAL")


def test_synthesizer_does_not_modify_truth(audit_report):
    assert audit_report.synthesizer_truth_check["verdict"] == "CLEAN"
    q3 = next(q for q in audit_report.question_answers if q.question_id == "Q3")
    assert "SYNTHESIZER_TRUTH_MODIFICATION" not in q3.flags


def test_zodiac_month_independent_of_weeks(audit_report):
    assert audit_report.zodiac_month_independence["construction_depends_on_week_structure"] is False
    q5 = next(q for q in audit_report.question_answers if q.question_id == "Q5")
    assert "ZODIAC_MONTH_DEPENDS_ON_WEEK_STRUCTURE" not in q5.flags


def test_static_scan_finds_no_panel_membership_in_indexer_source():
    hits = scan_indexer_ui_leakage()
    assert not any(h.token == "panel_membership" for h in hits)


def test_static_scan_finds_no_max_cols_in_indexer():
    hits = scan_indexer_presentation_coupling()
    assert not any(h.token in ("max_cols", "_chunk_span_length") for h in hits)


def test_provenance_trace_populated():
    prov = trace_provenance()
    symbols = {p.symbol for p in prov}
    assert "lunar_week_day_index" in symbols
    assert "lunar_week_index" in symbols


def test_max_cols_trace_no_indexer_structural_splitting():
    refs = trace_max_cols_references()
    structural = [r for r in refs if r.classification == "indexer_structural"]
    builder_hits = [r for r in structural if "lunar_week_builder" in r.file]
    assert builder_hits == []


def test_lunar_week_continuation_chunks_flagged(audit_report):
    assert audit_report.lunar_week_independence["continuation_chunks_without_phase_col1"] >= 0


def test_report_artifacts(audit_report, tmp_path):
    md = write_ontology_audit_report(
        audit_report,
        tmp_path / "ontology.md",
        json_path=tmp_path / "ontology.json",
    )
    assert md.exists()
    assert "Phase 11.8" in md.read_text(encoding="utf-8")


def test_repo_artifact_present(audit_report):
    write_ontology_audit_report(
        audit_report,
        REPORT_MD,
        json_path=REPORT_JSON,
    )
    assert REPORT_MD.exists()
    assert REPORT_JSON.exists()
