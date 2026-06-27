"""Phase 11.3 — read-only edge-case alignment audit tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from CALENDAR.api import CalendarQueryAPI
from CALENDAR.validation.phase11_3_edge_case_audit import (
    run_phase11_3_edge_case_audit,
    write_edge_case_audit_report,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
REPORT_MD = REPO_ROOT / "docs" / "PHASE11_3_EDGE_CASE_AUDIT.md"
REPORT_JSON = REPO_ROOT / "docs" / "PHASE11_3_EDGE_CASE_AUDIT.json"


@pytest.fixture(scope="module")
def api() -> CalendarQueryAPI:
    return CalendarQueryAPI()


@pytest.fixture(scope="module")
def audit_report(api: CalendarQueryAPI):
    return run_phase11_3_edge_case_audit(
        api.registry,
        api.calendar_registry,
        api.cache.event_graphs,
    )


def test_edge_case_audit_runs(audit_report):
    assert audit_report.align3_checked > 0
    assert audit_report.indexer_id
    assert len(audit_report.anchor_event_traces) > 0


def test_align3_failures_have_full_traces(audit_report):
    failures = audit_report.align3_failure_traces
    assert len(failures) == audit_report.align3_checked - audit_report.align3_passed
    for trace in failures:
        assert trace.si_truth.si_day_interval_id >= 0
        assert trace.failure_class is not None
        assert trace.priority.dominant_priority_applied


def test_week_and_month_analysis_populated(audit_report):
    assert audit_report.week_length_distribution
    assert audit_report.month_boundary_traces
    assert sum(audit_report.week_length_distribution.values()) > 0


def test_diagnostic_summary_coherent(audit_report):
    summary = audit_report.diagnostic_summary
    assert "priority_system_assessment" in summary
    assert "failure_nature" in summary
    assert audit_report.priority_consistency_summary["total_violations"] >= len(
        audit_report.align3_failure_traces
    )


def test_report_artifacts_generate(audit_report, tmp_path):
    md = write_edge_case_audit_report(
        audit_report,
        tmp_path / "audit.md",
        json_path=tmp_path / "audit.json",
    )
    assert md.exists()
    text = md.read_text(encoding="utf-8")
    assert "Phase 11.3" in text
    assert "ALIGN-3" in text
    assert (tmp_path / "audit.json").exists()


def test_repo_audit_artifact_present(audit_report):
    write_edge_case_audit_report(
        audit_report,
        REPORT_MD,
        json_path=REPORT_JSON,
    )
    assert REPORT_MD.exists()
    assert REPORT_JSON.exists()
