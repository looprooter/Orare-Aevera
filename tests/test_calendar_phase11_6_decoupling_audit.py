"""Phase 11.6 — read-only structural decoupling audit tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from CALENDAR.api import CalendarQueryAPI
from CALENDAR.validation.phase11_6_decoupling_audit import (
    run_phase11_6_decoupling_audit,
    scan_cross_layer_references,
    write_decoupling_audit_report,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
REPORT_MD = REPO_ROOT / "docs" / "PHASE11_6_DECOUPLING_AUDIT.md"
REPORT_JSON = REPO_ROOT / "docs" / "PHASE11_6_DECOUPLING_AUDIT.json"


@pytest.fixture(scope="module")
def api() -> CalendarQueryAPI:
    return CalendarQueryAPI()


@pytest.fixture(scope="module")
def audit_report(api: CalendarQueryAPI):
    return run_phase11_6_decoupling_audit(
        api.registry,
        api.calendar_registry,
        api.cache.event_graphs,
    )


def test_decoupling_audit_runs(audit_report):
    assert audit_report.purity_metrics.total_si_days > 0
    assert audit_report.closure_reason_breakdown


def test_verdict_layers_decoupled(audit_report):
    assert audit_report.verdict in ("PASS", "PARTIAL")
    assert "LUNAR_WEEK→ZODIAC_MONTH" not in audit_report.verdict_rationale


def test_static_scan_no_lunar_zodiac_segmentation():
    forbidden, edges = scan_cross_layer_references()
    assert not any(
        e.source == "LUNAR_WEEK" and e.target == "ZODIAC_MONTH" for e in edges
    )
    assert not any("_segment_by_zodiac" in f.token for f in forbidden)


def test_month_not_derived_from_week_count(audit_report):
    derived = [m for m in audit_report.month_source_audits if m.derived_from_week_count]
    assert len(derived) == 0


def test_ui_downstream_only(audit_report):
    assert audit_report.dependency_graph_summary["ui_downstream_only"] is True


def test_week_closure_replay_populated(audit_report):
    assert len(audit_report.week_closure_events) > 0
    assert "anchor_event" in audit_report.closure_reason_breakdown


def test_report_artifacts(audit_report, tmp_path):
    md = write_decoupling_audit_report(
        audit_report,
        tmp_path / "decouple.md",
        json_path=tmp_path / "decouple.json",
    )
    assert md.exists()
    assert "Phase 11.6" in md.read_text(encoding="utf-8")


def test_repo_artifact_present(audit_report):
    write_decoupling_audit_report(
        audit_report,
        REPORT_MD,
        json_path=REPORT_JSON,
    )
    assert REPORT_MD.exists()
    assert REPORT_JSON.exists()
